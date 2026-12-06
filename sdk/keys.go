//go:build linux

package trisense

import (
	"errors"
	"fmt"
	"io"

	"github.com/lavychen/trisense-kernel/sdk/internal/wgtypes"
)

// Key holds key material. Formatting and JSON/text encoding redact its value.
// Base64 explicitly exports it; callers must protect that output.
type Key struct{ value wgtypes.Key }

func GeneratePrivateKey() (Key, error)   { k, err := wgtypes.GeneratePrivateKey(); return Key{k}, err }
func GeneratePresharedKey() (Key, error) { k, err := wgtypes.GenerateKey(); return Key{k}, err }
func ParseKey(s string) (Key, error) {
	k, err := wgtypes.ParseKey(s)
	if err != nil {
		return Key{}, errors.New("trisense: invalid base64 key (expected 32 bytes)")
	}
	return Key{k}, nil
}
func (k Key) PublicKey() Key               { return Key{k.value.PublicKey()} }
func (k Key) Base64() string               { return k.value.String() }
func (k Key) String() string               { return "[REDACTED]" }
func (k Key) GoString() string             { return "trisense.Key{[REDACTED]}" }
func (k Key) MarshalText() ([]byte, error) { return []byte(k.String()), nil }

// Format redacts key material for every fmt verb, including numeric verbs.
func (k Key) Format(s fmt.State, verb rune) { _, _ = io.WriteString(s, "[REDACTED]") }
