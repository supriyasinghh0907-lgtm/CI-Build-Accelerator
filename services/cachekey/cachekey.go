// Package cachekey computes CI cache keys from lockfiles, the same way
// actions/cache keys are built: prefix + OS + hash of every matching file.
package cachekey

import (
	"crypto/sha256"
	"encoding/hex"
	"io"
	"os"
	"path/filepath"
	"sort"
	"strings"
)

// HashFiles returns a stable SHA-256 over the given files' paths and contents.
// Order does not matter; a missing file is an error.
func HashFiles(paths []string) (string, error) {
	sorted := append([]string(nil), paths...)
	sort.Strings(sorted)
	h := sha256.New()
	for _, p := range sorted {
		f, err := os.Open(p)
		if err != nil {
			return "", err
		}
		io.WriteString(h, filepath.ToSlash(p)+"\x00")
		if _, err := io.Copy(h, f); err != nil {
			f.Close()
			return "", err
		}
		f.Close()
	}
	return hex.EncodeToString(h.Sum(nil)), nil
}

// Key builds "<prefix>-<os>-<first 16 hex chars>".
func Key(prefix, goos string, paths []string) (string, error) {
	sum, err := HashFiles(paths)
	if err != nil {
		return "", err
	}
	return strings.Join([]string{prefix, goos, sum[:16]}, "-"), nil
}

// RestoreKeys returns progressively looser fallback keys, most specific first.
func RestoreKeys(prefix, goos string) []string {
	return []string{prefix + "-" + goos + "-", prefix + "-"}
}
