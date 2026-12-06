//go:build linux

// Read-only SDK example. Run in the network namespace which owns the devices.
package main

import (
	"encoding/json"
	"log"
	"os"

	trisense "github.com/lavychen/trisense-kernel/sdk"
)

func main() {
	c, err := trisense.New()
	if err != nil {
		log.Fatal(err)
	}
	defer c.Close()
	devices, err := c.Devices()
	if err != nil {
		log.Fatal(err)
	}
	if err := json.NewEncoder(os.Stdout).Encode(devices); err != nil {
		log.Fatal(err)
	}
}
