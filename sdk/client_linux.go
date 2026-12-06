//go:build linux

// Package trisense manages Linux TRISENSE links using RTNL and the trisense
// Generic Netlink family, version 1. It never falls back to another driver.
// A Client is bound to the calling thread's network namespace at New time.
// For namespace use, lock the OS thread before setns and New, or use a separate
// process. Close clients before leaving that namespace. No routes are managed.
package trisense

import (
	"errors"
	"fmt"
	"net"
	"os"
	"sync"
	"time"

	"github.com/lavychen/trisense-kernel/sdk/internal/wglinux"
	"github.com/lavychen/trisense-kernel/sdk/internal/wgtypes"
	"github.com/vishvananda/netlink"
	"golang.org/x/sys/unix"
)

const DefaultInterface = "tri-sec0"
const LinkType = "trisense"
const FamilyName = "trisense"
const FamilyVersion = 1

var ErrWrongType = errors.New("trisense: refusing non-trisense interface")
var ErrUnavailable = errors.New("trisense: Generic Netlink family unavailable")

// Device contains public status only; secrets are never returned by the SDK.
type Device struct {
	Name       string `json:"name"`
	Index      int    `json:"index"`
	Up         bool   `json:"up"`
	OperState  string `json:"oper_state"`
	PublicKey  string `json:"public_key"`
	ListenPort int    `json:"listen_port"`
	FwMark     uint32 `json:"fwmark"`
	Peers      []Peer `json:"peers"`
}
type Peer struct {
	PublicKey           string    `json:"public_key"`
	Endpoint            string    `json:"endpoint"`
	AllowedIPs          []string  `json:"allowed_ips"`
	PersistentKeepalive int       `json:"persistent_keepalive"`
	LastHandshakeTime   time.Time `json:"last_handshake_time"`
	RXBytes             int64     `json:"rx_bytes"`
	TXBytes             int64     `json:"tx_bytes"`
}

// Client serializes its own operations. Other processes can concurrently change
// links/configuration; callers must coordinate interface ownership externally.
type Client struct {
	mu     sync.Mutex
	genl   *wglinux.Client
	rtnl   *netlink.Handle
	closed bool
}

func New() (*Client, error) {
	g, available, err := wglinux.New()
	if err != nil {
		return nil, fmt.Errorf("trisense: open Generic Netlink: %w", err)
	}
	if !available {
		return nil, ErrUnavailable
	}
	r, err := netlink.NewHandle(unix.NETLINK_ROUTE)
	if err != nil {
		g.Close()
		return nil, fmt.Errorf("trisense: open RTNL: %w", err)
	}
	return &Client{genl: g, rtnl: r}, nil
}
func (c *Client) Close() error {
	c.mu.Lock()
	defer c.mu.Unlock()
	if c.closed {
		return nil
	}
	c.closed = true
	c.rtnl.Close()
	return c.genl.Close()
}
func (c *Client) link(name string) (netlink.Link, error) {
	if c.closed {
		return nil, os.ErrClosed
	}
	if err := ValidateName(name); err != nil {
		return nil, err
	}
	l, err := c.rtnl.LinkByName(name)
	if err != nil {
		return nil, err
	}
	if l.Type() != LinkType {
		return nil, ErrWrongType
	}
	return l, nil
}
func (c *Client) Create(name string) error {
	c.mu.Lock()
	defer c.mu.Unlock()
	if c.closed {
		return os.ErrClosed
	}
	if err := ValidateName(name); err != nil {
		return err
	}
	return c.rtnl.LinkAdd(&netlink.GenericLink{LinkAttrs: netlink.LinkAttrs{Name: name}, LinkType: LinkType})
}
func (c *Client) Delete(name string) error {
	c.mu.Lock()
	defer c.mu.Unlock()
	l, err := c.link(name)
	if err != nil {
		return err
	}
	return c.rtnl.LinkDel(l)
}
func (c *Client) Up(name string) error   { return c.setUp(name, true) }
func (c *Client) Down(name string) error { return c.setUp(name, false) }
func (c *Client) setUp(name string, up bool) error {
	c.mu.Lock()
	defer c.mu.Unlock()
	l, err := c.link(name)
	if err != nil {
		return err
	}
	if up {
		return c.rtnl.LinkSetUp(l)
	}
	return c.rtnl.LinkSetDown(l)
}
func (c *Client) Device(name string) (*Device, error) {
	c.mu.Lock()
	defer c.mu.Unlock()
	return c.device(name)
}
func (c *Client) device(name string) (*Device, error) {
	l, err := c.link(name)
	if err != nil {
		return nil, err
	}
	d, err := c.genl.Device(name)
	if err != nil {
		return nil, err
	}
	return publicDevice(d, l), nil
}
func (c *Client) Devices() ([]*Device, error) {
	c.mu.Lock()
	defer c.mu.Unlock()
	if c.closed {
		return nil, os.ErrClosed
	}
	links, err := c.rtnl.LinkList()
	if err != nil {
		return nil, err
	}
	out := make([]*Device, 0)
	for _, l := range links {
		if l.Type() != LinkType {
			continue
		}
		d, err := c.device(l.Attrs().Name)
		if err != nil {
			return nil, err
		}
		out = append(out, d)
	}
	return out, nil
}
func (c *Client) Peer(name string, key Key) (*Peer, error) {
	d, err := c.Device(name)
	if err != nil {
		return nil, err
	}
	for _, p := range d.Peers {
		if p.PublicKey == key.Base64() {
			return &p, nil
		}
	}
	return nil, os.ErrNotExist
}
func (c *Client) ConfigureDevice(name string, cfg Config) error {
	if err := cfg.Validate(); err != nil {
		return err
	}
	c.mu.Lock()
	defer c.mu.Unlock()
	if _, err := c.link(name); err != nil {
		return err
	}
	if err := c.genl.ConfigureDevice(name, cfg.upstream()); err != nil {
		return fmt.Errorf("trisense: configuration failed; earlier requests may have applied; re-query device: %w", err)
	}
	return nil
}
func publicDevice(d *wgtypes.Device, l netlink.Link) *Device {
	out := &Device{Name: d.Name, Index: l.Attrs().Index, Up: l.Attrs().Flags&net.FlagUp != 0, OperState: l.Attrs().OperState.String(), PublicKey: d.PublicKey.String(), ListenPort: d.ListenPort, FwMark: uint32(d.FirewallMark), Peers: make([]Peer, 0, len(d.Peers))}
	for _, p := range d.Peers {
		peer := Peer{PublicKey: p.PublicKey.String(), AllowedIPs: make([]string, 0, len(p.AllowedIPs)), PersistentKeepalive: int(p.PersistentKeepaliveInterval / time.Second), LastHandshakeTime: p.LastHandshakeTime, RXBytes: p.ReceiveBytes, TXBytes: p.TransmitBytes}
		if p.Endpoint != nil {
			peer.Endpoint = p.Endpoint.String()
		}
		for _, ip := range p.AllowedIPs {
			peer.AllowedIPs = append(peer.AllowedIPs, ip.String())
		}
		out.Peers = append(out.Peers, peer)
	}
	return out
}
