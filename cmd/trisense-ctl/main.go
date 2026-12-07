//go:build linux

package main

import (
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"strconv"
	"strings"
	"time"

	trisense "github.com/lavychen/trisense-kernel/sdk"
)

var commit = "dev"

var version = "dev" // Set from VERSION by the build; no CLI behavior changes.
const usage = `trisense-ctl version|genkey|genpsk|pubkey|create|delete|up|down|show|set|apply
All device commands: --interface NAME (default tri-sec0).
show: --json, --all
pubkey: --key-file FILE (default -, stdin)
set: --private-key-file FILE, --listen-port PORT, --fwmark MARK, --replace-peers
     --peer PUBLIC_KEY [--remove|--update-only] [--preshared-key-file FILE]
     [--endpoint IP:PORT] [--allowed-ips CIDR,...] [--replace-allowed-ips]
     [--keepalive SECONDS]
apply: --file FILE (restricted JSON file, or - for stdin)
Secrets are read from mode 0600/0400 files or stdin; never from key arguments.
Default updates are incremental. Explicit replace flags can remove configuration.
Configuration can span multiple requests; failure may leave partial changes.
`

func main() {
	if err := run(os.Args[1:], os.Stdin, os.Stdout); err != nil {
		fmt.Fprintln(os.Stderr, "trisense-ctl:", err)
		os.Exit(1)
	}
}
func flags(name string) *flag.FlagSet {
	f := flag.NewFlagSet(name, flag.ContinueOnError)
	f.SetOutput(io.Discard)
	return f
}
func parse(f *flag.FlagSet, args []string) error {
	if err := f.Parse(args); err != nil || f.NArg() != 0 {
		return errors.New("invalid arguments; use trisense-ctl help")
	}
	return nil
}
func run(args []string, in io.Reader, out io.Writer) error {
	if len(args) == 0 || args[0] == "help" || args[0] == "--help" {
		_, err := io.WriteString(out, usage)
		return err
	}
	cmd := args[0]
	args = args[1:]
	if cmd == "version" {
		if len(args) != 0 {
			return errors.New("version takes no arguments")
		}
		_, err := fmt.Fprintf(out, "trisense-ctl %s (%s)\n", version, commit)
		return err
	}
	if cmd == "genkey" || cmd == "genpsk" {
		if len(args) != 0 {
			return errors.New("key generation takes no arguments")
		}
		var k trisense.Key
		var err error
		if cmd == "genkey" {
			k, err = trisense.GeneratePrivateKey()
		} else {
			k, err = trisense.GeneratePresharedKey()
		}
		if err != nil {
			return err
		}
		_, err = fmt.Fprintln(out, k.Base64())
		return err
	}
	if cmd == "pubkey" {
		f := flags(cmd)
		path := f.String("key-file", "-", "")
		if err := parse(f, args); err != nil {
			return err
		}
		k, err := readKey(*path, in)
		if err != nil {
			return err
		}
		_, err = fmt.Fprintln(out, k.PublicKey().Base64())
		return err
	}
	f := flags(cmd)
	name := f.String("interface", trisense.DefaultInterface, "")
	var cfg trisense.Config
	var jsonOutput, all *bool
	switch cmd {
	case "create", "delete", "up", "down":
		if err := parse(f, args); err != nil {
			return err
		}
	case "show":
		jsonOutput = f.Bool("json", false, "")
		all = f.Bool("all", false, "")
		if err := parse(f, args); err != nil {
			return err
		}
		explicitName := false
		f.Visit(func(fl *flag.Flag) {
			if fl.Name == "interface" {
				explicitName = true
			}
		})
		if *all && explicitName {
			return errors.New("show --all cannot include --interface")
		}
	case "set":
		var err error
		cfg, err = parseSet(f, args, in)
		if err != nil {
			return err
		}
	case "apply":
		path := f.String("file", "", "")
		if err := parse(f, args); err != nil {
			return err
		}
		if *path == "" {
			return errors.New("apply requires --file")
		}
		var err error
		cfg, err = readConfig(*path, in)
		if err != nil {
			return err
		}
	default:
		return errors.New("unknown command; use trisense-ctl help")
	}
	if err := trisense.ValidateName(*name); err != nil {
		return err
	}
	if err := cfg.Validate(); err != nil {
		return err
	}
	c, err := trisense.New()
	if err != nil {
		return err
	}
	defer c.Close()
	switch cmd {
	case "create":
		return c.Create(*name)
	case "delete":
		return c.Delete(*name)
	case "up":
		return c.Up(*name)
	case "down":
		return c.Down(*name)
	case "set", "apply":
		return c.ConfigureDevice(*name, cfg)
	case "show":
		var ds []*trisense.Device
		if *all {
			ds, err = c.Devices()
		} else {
			var d *trisense.Device
			d, err = c.Device(*name)
			if err == nil {
				ds = []*trisense.Device{d}
			}
		}
		if err != nil {
			return err
		}
		return writeStatus(out, ds, *jsonOutput)
	}
	return nil
}
func parseSet(f *flag.FlagSet, args []string, in io.Reader) (trisense.Config, error) {
	private := f.String("private-key-file", "", "")
	port := f.String("listen-port", "", "")
	mark := f.String("fwmark", "", "")
	replace := f.Bool("replace-peers", false, "")
	peer := f.String("peer", "", "")
	remove := f.Bool("remove", false, "")
	update := f.Bool("update-only", false, "")
	psk := f.String("preshared-key-file", "", "")
	endpoint := f.String("endpoint", "", "")
	ips := f.String("allowed-ips", "", "")
	replaceIPs := f.Bool("replace-allowed-ips", false, "")
	keep := f.String("keepalive", "", "")
	var c trisense.Config
	if err := parse(f, args); err != nil {
		return c, err
	}
	provided := map[string]bool{}
	f.Visit(func(fl *flag.Flag) { provided[fl.Name] = true })
	for _, n := range []string{"private-key-file", "listen-port", "fwmark", "peer", "preshared-key-file", "endpoint", "keepalive"} {
		if provided[n] && f.Lookup(n).Value.String() == "" {
			return c, errors.New("empty configuration value")
		}
	}
	for n := range provided {
		if n == "remove" || n == "update-only" || n == "preshared-key-file" || n == "endpoint" || n == "allowed-ips" || n == "replace-allowed-ips" || n == "keepalive" {
			if *peer == "" {
				return c, errors.New("peer options require --peer")
			}
		}
	}
	if len(provided) == 0 || (len(provided) == 1 && provided["interface"]) {
		return c, errors.New("set requires configuration fields")
	}
	if *port != "" {
		n, err := strconv.ParseUint(*port, 10, 16)
		if err != nil {
			return c, errors.New("invalid listen port")
		}
		p := int(n)
		c.ListenPort = &p
	}
	if *mark != "" {
		n, err := strconv.ParseUint(*mark, 0, 32)
		if err != nil {
			return c, errors.New("invalid fwmark")
		}
		m := uint32(n)
		c.FwMark = &m
	}
	c.ReplacePeers = *replace
	if *private != "" {
		k, err := readKey(*private, in)
		if err != nil {
			return c, err
		}
		c.PrivateKey = &k
	}
	if *peer != "" {
		p, err := makePeer(*peer, *endpoint, splitIPs(*ips), nil)
		if err != nil {
			return c, err
		}
		p.Remove = *remove
		p.UpdateOnly = *update
		p.ReplaceAllowedIPs = *replaceIPs
		if *keep != "" {
			n, err := strconv.ParseUint(*keep, 10, 16)
			if err != nil {
				return c, errors.New("invalid keepalive seconds")
			}
			d := time.Duration(n) * time.Second
			p.PersistentKeepalive = &d
		}
		if *psk != "" {
			if *psk == "-" && *private == "-" {
				return c, errors.New("stdin can supply only one secret per command")
			}
			k, err := readKey(*psk, in)
			if err != nil {
				return c, err
			}
			p.PresharedKey = &k
		}
		c.Peers = []trisense.PeerConfig{p}
	}
	return c, c.Validate()
}
func splitIPs(s string) []string {
	if s == "" {
		return nil
	}
	return strings.Split(s, ",")
}
func writeStatus(out io.Writer, ds []*trisense.Device, asJSON bool) error {
	if asJSON {
		e := json.NewEncoder(out)
		e.SetIndent("", "  ")
		return e.Encode(ds)
	}
	for _, d := range ds {
		if _, err := fmt.Fprintf(out, "interface: %s\n  up: %t, state: %s\n  public key: %s\n  listen port: %d\n  fwmark: %#x\n", d.Name, d.Up, d.OperState, d.PublicKey, d.ListenPort, d.FwMark); err != nil {
			return err
		}
		for _, p := range d.Peers {
			if _, err := fmt.Fprintf(out, "  peer: %s\n    endpoint: %s\n    allowed ips: %s\n    keepalive: %ds\n    last handshake: %s\n    rx: %d bytes, tx: %d bytes\n", p.PublicKey, p.Endpoint, strings.Join(p.AllowedIPs, ", "), p.PersistentKeepalive, p.LastHandshakeTime.Format(time.RFC3339Nano), p.RXBytes, p.TXBytes); err != nil {
				return err
			}
		}
	}
	return nil
}
