//go:build linux

package wglinux

import (
	"testing"

	"github.com/lavychen/trisense-kernel/sdk/internal/wgtest"
	"github.com/lavychen/trisense-kernel/sdk/internal/wgtypes"
	"github.com/mdlayher/genetlink"
	"github.com/mdlayher/genetlink/genltest"
	"github.com/mdlayher/netlink"
	"golang.org/x/sys/unix"
)

func TestTrisenseRejectsFamilyVersion(t *testing.T) {
	conn := genltest.Dial(genltest.ServeFamily(genetlink.Family{ID: 99, Version: 2, Name: "trisense"}, func(_ genetlink.Message, _ netlink.Message) ([]genetlink.Message, error) {
		t.Fatal("unexpected device request")
		return nil, nil
	}))
	_, ok, err := initClient(conn)
	if ok || err == nil {
		t.Fatal("unsupported family version accepted")
	}
}
func TestTrisensePartialBatchFailure(t *testing.T) {
	calls := 0
	c := testClient(t, func(_ genetlink.Message, _ netlink.Message) ([]genetlink.Message, error) {
		calls++
		if calls == 2 {
			return nil, genltest.Error(int(unix.EPERM))
		}
		return []genetlink.Message{{}}, nil
	})
	defer c.Close()
	cfg := wgtypes.Config{ReplacePeers: true}
	for i := 0; i < 33; i++ {
		cfg.Peers = append(cfg.Peers, wgtypes.PeerConfig{PublicKey: wgtest.MustPublicKey()})
	}
	if err := c.ConfigureDevice("tri-test", cfg); err == nil || calls != 2 {
		t.Fatal("batch failure must stop and return error after earlier success")
	}
}
func TestPinnedK01UAPI(t *testing.T) {
	// Values checked against kernel/upstream/include/uapi/linux/wireguard.h at
	// the frozen K01 baseline. New AllowedIP FLAGS=4 is not needed by this SDK.
	groups := [][]int{
		{unix.WG_CMD_GET_DEVICE, unix.WG_CMD_SET_DEVICE},
		{unix.WGDEVICE_A_UNSPEC, unix.WGDEVICE_A_IFINDEX, unix.WGDEVICE_A_IFNAME, unix.WGDEVICE_A_PRIVATE_KEY, unix.WGDEVICE_A_PUBLIC_KEY, unix.WGDEVICE_A_FLAGS, unix.WGDEVICE_A_LISTEN_PORT, unix.WGDEVICE_A_FWMARK, unix.WGDEVICE_A_PEERS},
		{unix.WGPEER_A_UNSPEC, unix.WGPEER_A_PUBLIC_KEY, unix.WGPEER_A_PRESHARED_KEY, unix.WGPEER_A_FLAGS, unix.WGPEER_A_ENDPOINT, unix.WGPEER_A_PERSISTENT_KEEPALIVE_INTERVAL, unix.WGPEER_A_LAST_HANDSHAKE_TIME, unix.WGPEER_A_RX_BYTES, unix.WGPEER_A_TX_BYTES, unix.WGPEER_A_ALLOWEDIPS, unix.WGPEER_A_PROTOCOL_VERSION},
		{unix.WGALLOWEDIP_A_UNSPEC, unix.WGALLOWEDIP_A_FAMILY, unix.WGALLOWEDIP_A_IPADDR, unix.WGALLOWEDIP_A_CIDR_MASK},
	}
	for g, values := range groups {
		for want, got := range values {
			if got != want {
				t.Fatalf("UAPI group %d index %d mismatch", g, want)
			}
		}
	}
	if unix.WG_GENL_VERSION != 1 || unix.WG_KEY_LEN != 32 || unix.WGDEVICE_F_REPLACE_PEERS != 1 || unix.WGPEER_F_REMOVE_ME != 1 || unix.WGPEER_F_REPLACE_ALLOWEDIPS != 2 || unix.WGPEER_F_UPDATE_ONLY != 4 {
		t.Fatal("UAPI flags/version/key length mismatch")
	}
}
