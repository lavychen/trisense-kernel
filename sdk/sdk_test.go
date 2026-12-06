//go:build linux

package trisense

import (
	"encoding/hex"
	"encoding/json"
	"fmt"
	"net"
	"strings"
	"testing"
	"time"

	"github.com/lavychen/trisense-kernel/sdk/internal/wgtypes"
	"github.com/vishvananda/netlink"
)

func TestKeyKnownVectorAndRedaction(t *testing.T) {
	// RFC 7748 section 6.1 Alice's private/public X25519 test vector.
	b, _ := hex.DecodeString("77076d0a7318a57d3c16c17251b26645df4c2f87ebc0992ab177fba51db92c2a")
	raw, _ := wgtypes.NewKey(b)
	k, err := ParseKey(raw.String())
	if err != nil {
		t.Fatal(err)
	}
	want := "8520f0098930a754748b7ddcb43ef75a0dbf3a0d26381af4eba4a98eaa9b4e6a"
	got, _ := hex.DecodeString(want)
	pub, _ := wgtypes.NewKey(got)
	if k.PublicKey().Base64() != pub.String() {
		t.Fatal("public key differs from RFC 7748 vector")
	}
	generated, err := GeneratePrivateKey()
	if err != nil {
		t.Fatal(err)
	}
	if generated.value[0]&7 != 0 || generated.value[31]&128 != 0 || generated.value[31]&64 == 0 {
		t.Fatal("private key clamping invalid")
	}
	psk, err := GeneratePresharedKey()
	if err != nil || psk == (Key{}) {
		t.Fatal("preshared key generation failed")
	}
	encoded, _ := json.Marshal(Config{PrivateKey: &k, Peers: []PeerConfig{{PresharedKey: &psk}}})
	for _, s := range []string{string(encoded), fmt.Sprintf("%v %+v %#v %d %x", k, k, k, k, k), fmt.Sprint(&k)} {
		if strings.Contains(s, k.Base64()) || strings.Contains(s, psk.Base64()) {
			t.Fatal("secret escaped redaction")
		}
	}
	if _, err := ParseKey("private-value-not-valid"); err == nil || strings.Contains(err.Error(), "private-value-not-valid") {
		t.Fatal("unsafe key parsing error")
	}
}
func TestValidate(t *testing.T) {
	key, _ := GeneratePrivateKey()
	pub := key.PublicKey()
	portBad := 65536
	fractional := time.Millisecond
	negative := -time.Second
	tests := []Config{
		{ListenPort: &portBad},
		{Peers: []PeerConfig{{}}},
		{Peers: []PeerConfig{{PublicKey: pub}, {PublicKey: pub}}},
		{Peers: []PeerConfig{{PublicKey: pub, Remove: true, UpdateOnly: true}}},
		{ReplacePeers: true, Peers: []PeerConfig{{PublicKey: pub, UpdateOnly: true}}},
		{Peers: []PeerConfig{{PublicKey: pub, Endpoint: &net.UDPAddr{IP: net.ParseIP("192.0.2.1"), Port: 65536}}}},
		{Peers: []PeerConfig{{PublicKey: pub, Endpoint: &net.UDPAddr{IP: net.IPv6loopback, Port: 1, Zone: "eth0"}}}},
		{Peers: []PeerConfig{{PublicKey: pub, PersistentKeepalive: &fractional}}},
		{Peers: []PeerConfig{{PublicKey: pub, PersistentKeepalive: &negative}}},
		{Peers: []PeerConfig{{PublicKey: pub, AllowedIPs: []net.IPNet{{IP: net.IPv4(1, 2, 3, 4), Mask: net.IPMask{255, 0, 255, 0}}}}}},
	}
	for i, c := range tests {
		if c.Validate() == nil {
			t.Errorf("invalid configuration %d accepted", i)
		}
	}
	zero := 0
	max := uint32(0xffffffff)
	keep := 65535 * time.Second
	valid := Config{ListenPort: &zero, FwMark: &max, ReplacePeers: true, Peers: []PeerConfig{{PublicKey: pub, PersistentKeepalive: &keep, ReplaceAllowedIPs: true}}}
	if err := valid.Validate(); err != nil {
		t.Fatal(err)
	}
	if (Config{}).ReplacePeers {
		t.Fatal("replacement must be opt in")
	}
	for _, n := range []string{"", ".", "..", "eth/0", "eth 0", "eth\x00", "0123456789012345"} {
		if ValidateName(n) == nil {
			t.Fatal("invalid interface name accepted")
		}
	}
	if err := ValidateName(DefaultInterface); err != nil {
		t.Fatal(err)
	}
}
func TestPublicStatusDropsSecrets(t *testing.T) {
	private, _ := wgtypes.GeneratePrivateKey()
	psk, _ := wgtypes.GenerateKey()
	d := &wgtypes.Device{Name: DefaultInterface, PrivateKey: private, PublicKey: private.PublicKey(), Peers: []wgtypes.Peer{{PublicKey: private.PublicKey(), PresharedKey: psk, ReceiveBytes: 123, TransmitBytes: 456}}}
	status := publicDevice(d, &netlink.GenericLink{LinkAttrs: netlink.LinkAttrs{Name: DefaultInterface, Flags: net.FlagUp}})
	b, err := json.Marshal(status)
	if err != nil {
		t.Fatal(err)
	}
	for _, secret := range []string{private.String(), psk.String(), "private_key", "preshared_key"} {
		if strings.Contains(string(b), secret) {
			t.Fatal("secret in public status")
		}
	}
	if !status.Up || status.Peers[0].RXBytes != 123 || status.Peers[0].TXBytes != 456 {
		t.Fatal("incomplete status")
	}
}
