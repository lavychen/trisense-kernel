//go:build linux

// Explicit VM acceptance helper; never invoked by make test-tools.
package main

import (
	"errors"
	"fmt"
	"net"
	"os"
	"time"

	trisense "github.com/lavychen/trisense-kernel/sdk"
)

func must(err error) {
	if err != nil {
		panic(err)
	}
}
func require(ok bool, msg string) {
	if !ok {
		panic(msg)
	}
}
func main() {
	c, err := trisense.New()
	must(err)
	defer c.Close()
	const name = "tri-sdk"
	must(c.Create(name))
	defer c.Delete(name)
	d, err := c.Device(name)
	must(err)
	require(!d.Up, "initial state")
	must(c.Up(name))
	d, err = c.Device(name)
	must(err)
	require(d.Up, "up state")
	must(c.Down(name))
	d, err = c.Device(name)
	must(err)
	require(!d.Up, "down state")
	private, err := trisense.GeneratePrivateKey()
	must(err)
	psk, err := trisense.GeneratePresharedKey()
	must(err)
	peer1, err := trisense.GeneratePrivateKey()
	must(err)
	pub1 := peer1.PublicKey()
	peer2, err := trisense.GeneratePrivateKey()
	must(err)
	pub2 := peer2.PublicKey()
	port := 43101
	mark := uint32(0xfedcba98)
	keep := 5 * time.Second
	_, ipn, err := net.ParseCIDR("198.18.1.1/32")
	must(err)
	endpoint := &net.UDPAddr{IP: net.ParseIP("192.0.2.2"), Port: 43102}
	must(c.ConfigureDevice(name, trisense.Config{PrivateKey: &private, ListenPort: &port, FwMark: &mark, Peers: []trisense.PeerConfig{{PublicKey: pub1, PresharedKey: &psk, Endpoint: endpoint, AllowedIPs: []net.IPNet{*ipn}, PersistentKeepalive: &keep}}}))
	d, err = c.Device(name)
	must(err)
	require(d.PublicKey == private.PublicKey().Base64() && d.ListenPort == port && d.FwMark == mark, "device config readback")
	p, err := c.Peer(name, pub1)
	must(err)
	require(p.Endpoint == endpoint.String() && len(p.AllowedIPs) == 1 && p.PersistentKeepalive == 5, "peer readback")
	must(c.ConfigureDevice(name, trisense.Config{Peers: []trisense.PeerConfig{{PublicKey: pub2}}}))
	keep = 7 * time.Second
	must(c.ConfigureDevice(name, trisense.Config{Peers: []trisense.PeerConfig{{PublicKey: pub1, UpdateOnly: true, PersistentKeepalive: &keep}}}))
	d, err = c.Device(name)
	must(err)
	require(len(d.Peers) == 2, "incremental preserved other peer")
	must(c.ConfigureDevice(name, trisense.Config{Peers: []trisense.PeerConfig{{PublicKey: pub2, Remove: true}}}))
	if _, err = c.Peer(name, pub2); !errors.Is(err, os.ErrNotExist) {
		panic("peer delete")
	}
	// Exercise retained batching and multipart merge against the real kernel.
	peers := make([]trisense.PeerConfig, 40)
	for i := range peers {
		key, err := trisense.GeneratePrivateKey()
		must(err)
		peers[i].PublicKey = key.PublicKey()
	}
	for i := 0; i < 600; i++ {
		_, n, err := net.ParseCIDR(fmt.Sprintf("10.200.%d.%d/32", i/256, i%256))
		must(err)
		peers[0].AllowedIPs = append(peers[0].AllowedIPs, *n)
	}
	peers[0].ReplaceAllowedIPs = true
	must(c.ConfigureDevice(name, trisense.Config{ReplacePeers: true, Peers: peers}))
	d, err = c.Device(name)
	must(err)
	require(len(d.Peers) == 40, "large replacement peer count")
	p, err = c.Peer(name, peers[0].PublicKey)
	must(err)
	require(len(p.AllowedIPs) == 600, "large AllowedIPs multipart readback")
	must(c.ConfigureDevice(name, trisense.Config{ReplacePeers: true, Peers: []trisense.PeerConfig{{PublicKey: pub1}}}))
	d, err = c.Device(name)
	must(err)
	require(len(d.Peers) == 1, "explicit replacement")
	bad := 65536
	require(c.ConfigureDevice(name, trisense.Config{ListenPort: &bad, ReplacePeers: true}) != nil, "invalid config rejected")
	d, err = c.Device(name)
	must(err)
	require(len(d.Peers) == 1 && d.ListenPort == port, "validation precedes mutation")
	// wg-k02 was created by the lab driver, exclusively in this namespace.
	for _, fn := range []func() error{
		func() error { _, err := c.Device("wg-k02"); return err },
		func() error { return c.Up("wg-k02") }, func() error { return c.Down("wg-k02") },
		func() error { return c.Delete("wg-k02") },
		func() error { return c.ConfigureDevice("wg-k02", trisense.Config{ReplacePeers: true}) },
	} {
		require(errors.Is(fn(), trisense.ErrWrongType), "native isolation")
	}
	all, err := c.Devices()
	must(err)
	found := false
	for _, dev := range all {
		require(dev.Name != "wg-k02", "native filtering")
		if dev.Name == name {
			found = true
		}
	}
	require(found, "list devices")
	must(c.ConfigureDevice(name, trisense.Config{ReplacePeers: true}))
	d, err = c.Device(name)
	must(err)
	require(len(d.Peers) == 0, "explicit empty replacement")
	must(c.Delete(name))
	_, err = c.Device(name)
	require(err != nil, "delete query")
	fmt.Println("SDK_DEVICE_KEY_PEER_INCREMENTAL_REPLACE_STATS_NATIVE: PASS")
	fmt.Println("SDK_LARGE_CONFIG: PASS (40 peers, 600 AllowedIPs; real batching and multipart readback)")
}
