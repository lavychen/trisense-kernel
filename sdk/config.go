//go:build linux

package trisense

import (
	"errors"
	"fmt"
	"net"
	"strings"
	"time"

	"github.com/lavychen/trisense-kernel/sdk/internal/wgtypes"
)

// Config changes only specified fields. ReplacePeers must be explicitly true
// to remove unspecified peers. Requests may be split into batches and are NOT
// atomic: any error may leave preceding changes applied. Re-query on failure.
type Config struct {
	PrivateKey   *Key `json:"-"`
	ListenPort   *int
	FwMark       *uint32
	ReplacePeers bool
	Peers        []PeerConfig
}

// PeerConfig adds or updates one peer by default. UpdateOnly follows the kernel
// semantics: an absent peer is silently ignored. AllowedIPs append by default;
// ReplaceAllowedIPs explicitly replaces (or clears) that peer's prefix list.
type PeerConfig struct {
	PublicKey           Key
	Remove              bool
	UpdateOnly          bool
	PresharedKey        *Key `json:"-"`
	Endpoint            *net.UDPAddr
	PersistentKeepalive *time.Duration
	ReplaceAllowedIPs   bool
	AllowedIPs          []net.IPNet
}

func ValidateName(name string) error {
	if len(name) == 0 || len(name) > 15 || name == "." || name == ".." || strings.ContainsAny(name, "/:%") {
		return errors.New("trisense: invalid interface name")
	}
	for _, c := range name {
		if c <= 32 || c == 127 {
			return errors.New("trisense: invalid interface name")
		}
	}
	return nil
}

// Validate checks the entire configuration before the first modifying request.
func (c Config) Validate() error {
	if c.ListenPort != nil && (*c.ListenPort < 0 || *c.ListenPort > 65535) {
		return errors.New("trisense: listen port must be 0..65535")
	}
	seen := make(map[Key]bool)
	for i, p := range c.Peers {
		fail := func(s string) error { return fmt.Errorf("trisense: peer %d: %s", i, s) }
		if p.PublicKey == (Key{}) {
			return fail("public key is required and must be nonzero")
		}
		if seen[p.PublicKey] {
			return fail("duplicate peer public key")
		}
		seen[p.PublicKey] = true
		if p.Remove && (p.UpdateOnly || p.PresharedKey != nil || p.Endpoint != nil || p.PersistentKeepalive != nil || p.ReplaceAllowedIPs || len(p.AllowedIPs) > 0) {
			return fail("remove cannot include update fields")
		}
		if c.ReplacePeers && (p.Remove || p.UpdateOnly) {
			return fail("replace peers cannot include remove or update-only")
		}
		if p.Endpoint != nil && (p.Endpoint.IP.To16() == nil || p.Endpoint.IP.IsUnspecified() || p.Endpoint.Port < 1 || p.Endpoint.Port > 65535 || p.Endpoint.Zone != "") {
			return fail("endpoint requires a literal IP and port 1..65535, without zone")
		}
		if p.PersistentKeepalive != nil && (*p.PersistentKeepalive < 0 || *p.PersistentKeepalive > 65535*time.Second || *p.PersistentKeepalive%time.Second != 0) {
			return fail("keepalive must be whole seconds in 0..65535")
		}
		for _, ipn := range p.AllowedIPs {
			_, bits := ipn.Mask.Size()
			if ipn.IP.To16() == nil || (ipn.IP.To4() != nil && bits != 32) || (ipn.IP.To4() == nil && bits != 128) {
				return fail("invalid AllowedIPs address or mask")
			}
		}
	}
	return nil
}

func (c Config) upstream() wgtypes.Config {
	out := wgtypes.Config{ListenPort: c.ListenPort, ReplacePeers: c.ReplacePeers}
	if c.PrivateKey != nil {
		k := c.PrivateKey.value
		out.PrivateKey = &k
	}
	if c.FwMark != nil {
		mark := int(*c.FwMark)
		out.FirewallMark = &mark
	}
	for _, p := range c.Peers {
		pc := wgtypes.PeerConfig{PublicKey: p.PublicKey.value, Remove: p.Remove, UpdateOnly: p.UpdateOnly, Endpoint: p.Endpoint, PersistentKeepaliveInterval: p.PersistentKeepalive, ReplaceAllowedIPs: p.ReplaceAllowedIPs, AllowedIPs: p.AllowedIPs}
		if p.PresharedKey != nil {
			k := p.PresharedKey.value
			pc.PresharedKey = &k
		}
		out.Peers = append(out.Peers, pc)
	}
	return out
}
