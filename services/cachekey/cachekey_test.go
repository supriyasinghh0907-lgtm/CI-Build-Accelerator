package cachekey

import (
	"os"
	"path/filepath"
	"testing"
)

func write(t *testing.T, dir, name, body string) string {
	t.Helper()
	p := filepath.Join(dir, name)
	if err := os.WriteFile(p, []byte(body), 0o644); err != nil {
		t.Fatal(err)
	}
	return p
}

func TestKeyStableAcrossOrder(t *testing.T) {
	d := t.TempDir()
	a, b := write(t, d, "a.lock", "x"), write(t, d, "b.lock", "y")
	k1, _ := Key("pip", "linux", []string{a, b})
	k2, _ := Key("pip", "linux", []string{b, a})
	if k1 != k2 {
		t.Fatalf("order changed key: %s vs %s", k1, k2)
	}
}

func TestKeyChangesWhenLockfileChanges(t *testing.T) {
	d := t.TempDir()
	p := write(t, d, "requirements.txt", "pandas==2.2.3")
	k1, _ := Key("pip", "linux", []string{p})
	write(t, d, "requirements.txt", "pandas==2.2.4")
	k2, _ := Key("pip", "linux", []string{p})
	if k1 == k2 {
		t.Fatal("key did not change after lockfile edit")
	}
}

func TestMissingFileErrors(t *testing.T) {
	if _, err := Key("go", "linux", []string{"/does/not/exist"}); err == nil {
		t.Fatal("expected error")
	}
}

func TestRestoreKeysMostSpecificFirst(t *testing.T) {
	r := RestoreKeys("go", "linux")
	if len(r) != 2 || r[0] != "go-linux-" || r[1] != "go-" {
		t.Fatalf("unexpected restore keys %v", r)
	}
}
