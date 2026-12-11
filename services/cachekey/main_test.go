package cachekey

import "testing"

func BenchmarkHashFiles(b *testing.B) {
	d := b.TempDir()
	p := d + "/big.lock"
	data := make([]byte, 4<<20)
	_ = writeBytes(p, data)
	for i := 0; i < b.N; i++ {
		if _, err := HashFiles([]string{p}); err != nil {
			b.Fatal(err)
		}
	}
}
