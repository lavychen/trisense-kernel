//go:build linux

package main

import (
	"encoding/json"
	"errors"
	"io"
	"net"
	"net/netip"
	"os"
	"path/filepath"
	"strings"
	"time"

	trisense "github.com/lavychen/trisense-kernel/sdk"
	"golang.org/x/sys/unix"
)

func makePeer(pub, endpoint string, ips []string, keep *int) (trisense.PeerConfig, error) {
	var p trisense.PeerConfig
	k, err := trisense.ParseKey(pub)
	if err != nil {
		return p, err
	}
	p.PublicKey = k
	if endpoint != "" {
		a, err := netip.ParseAddrPort(endpoint)
		if err != nil || a.Addr().Zone() != "" {
			return p, errors.New("invalid literal endpoint IP:port")
		}
		p.Endpoint = &net.UDPAddr{IP: net.IP(a.Addr().AsSlice()), Port: int(a.Port())}
	}
	for _, s := range ips {
		_, n, err := net.ParseCIDR(s)
		if err != nil {
			return p, errors.New("invalid AllowedIPs CIDR")
		}
		p.AllowedIPs = append(p.AllowedIPs, *n)
	}
	if keep != nil {
		if *keep < 0 || *keep > 65535 {
			return p, errors.New("invalid keepalive seconds")
		}
		d := time.Duration(*keep) * time.Second
		p.PersistentKeepalive = &d
	}
	return p, nil
}

// Refuse symlinks and group/other permissions. Nonblocking open avoids a FIFO
// substitution blocking before the regular-file check.
func readRestricted(path string, in io.Reader, limit int64) ([]byte, error) {
	var r io.Reader = in
	if path != "-" {
		fd, err := unix.Open(path, unix.O_RDONLY|unix.O_NOFOLLOW|unix.O_NONBLOCK|unix.O_CLOEXEC, 0)
		if err != nil {
			return nil, errors.New("cannot open restricted input file")
		}
		file := os.NewFile(uintptr(fd), "restricted-input")
		defer file.Close()
		st, err := file.Stat()
		if err != nil || !st.Mode().IsRegular() || st.Mode().Perm()&0077 != 0 {
			return nil, errors.New("input must be a regular file with no group/other permissions (0600 or 0400)")
		}
		r = file
	}
	b, err := io.ReadAll(io.LimitReader(r, limit+1))
	if err != nil {
		return nil, errors.New("cannot read restricted input")
	}
	if int64(len(b)) > limit {
		return nil, errors.New("restricted input exceeds size limit")
	}
	return b, nil
}
func readKey(path string, in io.Reader) (trisense.Key, error) {
	b, err := readRestricted(path, in, 1024)
	if err != nil {
		return trisense.Key{}, err
	}
	return trisense.ParseKey(strings.TrimSpace(string(b)))
}

type fileConfig struct {
	PrivateKeyFile string     `json:"private_key_file"`
	ListenPort     *int       `json:"listen_port"`
	FwMark         *uint32    `json:"fwmark"`
	ReplacePeers   bool       `json:"replace_peers"`
	Peers          []filePeer `json:"peers"`
}
type filePeer struct {
	PublicKey           string   `json:"public_key"`
	Remove              bool     `json:"remove"`
	UpdateOnly          bool     `json:"update_only"`
	PresharedKeyFile    string   `json:"preshared_key_file"`
	Endpoint            string   `json:"endpoint"`
	AllowedIPs          []string `json:"allowed_ips"`
	ReplaceAllowedIPs   bool     `json:"replace_allowed_ips"`
	PersistentKeepalive *int     `json:"persistent_keepalive"`
}

func readConfig(path string, in io.Reader) (trisense.Config, error) {
	var c trisense.Config
	b, err := readRestricted(path, in, 8<<20)
	if err != nil {
		return c, err
	}
	d := json.NewDecoder(strings.NewReader(string(b)))
	d.DisallowUnknownFields()
	var fc fileConfig
	if err := d.Decode(&fc); err != nil {
		return c, errors.New("invalid JSON configuration (unknown field, type or syntax)")
	}
	var extra any
	if err := d.Decode(&extra); err != io.EOF {
		return c, errors.New("configuration must contain exactly one JSON object")
	}
	if strings.TrimSpace(string(b)) == "null" {
		return c, errors.New("configuration must be a JSON object")
	}
	secret := func(p string) (trisense.Key, error) {
		if p == "-" {
			return trisense.Key{}, errors.New("apply secret references must be files; stdin is reserved for JSON")
		}
		if !filepath.IsAbs(p) && path != "-" {
			p = filepath.Join(filepath.Dir(path), p)
		}
		return readKey(p, in)
	}
	c = trisense.Config{ListenPort: fc.ListenPort, FwMark: fc.FwMark, ReplacePeers: fc.ReplacePeers}
	if fc.PrivateKeyFile != "" {
		k, err := secret(fc.PrivateKeyFile)
		if err != nil {
			return c, err
		}
		c.PrivateKey = &k
	}
	for _, fp := range fc.Peers {
		p, err := makePeer(fp.PublicKey, fp.Endpoint, fp.AllowedIPs, fp.PersistentKeepalive)
		if err != nil {
			return c, err
		}
		p.Remove = fp.Remove
		p.UpdateOnly = fp.UpdateOnly
		p.ReplaceAllowedIPs = fp.ReplaceAllowedIPs
		if fp.PresharedKeyFile != "" {
			k, err := secret(fp.PresharedKeyFile)
			if err != nil {
				return c, err
			}
			p.PresharedKey = &k
		}
		c.Peers = append(c.Peers, p)
	}
	return c, c.Validate()
}
