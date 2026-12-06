//go:build linux

package main

import (
	"bytes"
	"encoding/json"
	"os"
	"path/filepath"
	"strings"
	"testing"

	trisense "github.com/lavychen/trisense-kernel/sdk"
)

func TestKeyCommandsAndSecretFiles(t *testing.T) {
	var secret, pub, psk bytes.Buffer
	for _, x := range []struct {
		cmd string
		out *bytes.Buffer
	}{{"genkey", &secret}, {"genpsk", &psk}} {
		if err := run([]string{x.cmd}, strings.NewReader(""), x.out); err != nil {
			t.Fatal(err)
		}
	}
	if err := run([]string{"pubkey"}, &secret, &pub); err != nil {
		t.Fatal(err)
	}
	if _, err := trisense.ParseKey(strings.TrimSpace(pub.String())); err != nil {
		t.Fatal(err)
	}
	k, _ := trisense.GeneratePrivateKey()
	path := filepath.Join(t.TempDir(), "key")
	if err := os.WriteFile(path, []byte(k.Base64()), 0600); err != nil {
		t.Fatal(err)
	}
	if _, err := readKey(path, nil); err != nil {
		t.Fatal(err)
	}
	if err := os.Chmod(path, 0644); err != nil {
		t.Fatal(err)
	}
	if _, err := readKey(path, nil); err == nil {
		t.Fatal("world-readable key accepted")
	}
	if err := os.Chmod(path, 0600); err != nil {
		t.Fatal(err)
	}
	link := path + ".link"
	if err := os.Symlink(path, link); err != nil {
		t.Fatal(err)
	}
	if _, err := readKey(link, nil); err == nil {
		t.Fatal("symlink accepted")
	}
	_, err := readKey("-", strings.NewReader("sensitive-invalid-key"))
	if err == nil || strings.Contains(err.Error(), "sensitive-invalid-key") {
		t.Fatal("unsafe error output")
	}
}
func TestConfigurationValidation(t *testing.T) {
	k, _ := trisense.GeneratePrivateKey()
	pub := k.PublicKey().Base64()
	for _, args := range [][]string{
		{"--listen-port", "65536"}, {"--fwmark", "4294967296"}, {"--endpoint", "192.0.2.1:1"},
		{"--peer", pub, "--keepalive", "-1"}, {"--peer", pub, "--endpoint", "example.com:80"},
		{"--peer", pub, "--allowed-ips", "192.0.2.1/99"}, {"--peer", pub, "--remove", "--keepalive", "10"},
		{"--peer", pub, "--update-only", "--replace-peers"}, {"--private-key", "sensitive-key"}, {"--listen-port", ""},
	} {
		if _, err := parseSet(flags("set"), args, strings.NewReader("")); err == nil {
			t.Fatal("invalid arguments accepted")
		}
	}
	c, err := parseSet(flags("set"), []string{"--listen-port", "0", "--fwmark", "0xffffffff", "--peer", pub, "--allowed-ips", "192.0.2.1/32", "--keepalive", "0"}, nil)
	if err != nil || c.ReplacePeers || c.Peers[0].ReplaceAllowedIPs {
		t.Fatal("incremental set failed")
	}
	for _, s := range []string{`{"private_key":"secret-value"}`, `{"replace_peers":"secret-value"}`, `{} {}`, `null`, `{"listen_port":65536}`} {
		_, err := readConfig("-", strings.NewReader(s))
		if err == nil || strings.Contains(err.Error(), "secret-value") {
			t.Fatal("invalid JSON or unsafe error")
		}
	}
	c, err = readConfig("-", strings.NewReader(`{"replace_peers":true,"peers":[]}`))
	if err != nil || !c.ReplacePeers {
		t.Fatal("explicit empty replacement failed")
	}
}
func TestStatusJSONAndText(t *testing.T) {
	ds := []*trisense.Device{{Name: "tri-sec0", ListenPort: 51820, Peers: []trisense.Peer{{PublicKey: "public", RXBytes: 123, TXBytes: 456, AllowedIPs: []string{"192.0.2.1/32"}}}}}
	for _, asJSON := range []bool{false, true} {
		var out bytes.Buffer
		if err := writeStatus(&out, ds, asJSON); err != nil {
			t.Fatal(err)
		}
		if asJSON {
			var decoded []trisense.Device
			if err := json.Unmarshal(out.Bytes(), &decoded); err != nil || decoded[0].Peers[0].RXBytes != 123 {
				t.Fatal("incorrect JSON status")
			}
		}
		for _, s := range []string{"private", "preshared"} {
			if strings.Contains(out.String(), s) {
				t.Fatal("secret field in status")
			}
		}
	}
}
