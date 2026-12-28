set -eu
t=${TARGET:-aarch64-linux-android}
case "$t" in
  aarch64-linux-android)
    export CARGO_TARGET_AARCH64_LINUX_ANDROID_LINKER="$ANDROID_NDK_HOME/toolchains/llvm/prebuilt/darwin-x86_64/bin/clang"
    export RUSTFLAGS="-C link-arg=--target=${t}24 -C link-arg=-Wl,-z,max-page-size=16384,--pack-dyn-relocs=android"
    file=libprobe.so; map=-Wl,-Map= ;;
  aarch64-apple-darwin)
    export MACOSX_DEPLOYMENT_TARGET=10.15 RUSTFLAGS="-C link-arg=-Wl,-headerpad_max_install_names"
    file=libprobe.dylib; map=-Wl,-map, ;;
  wasm32-unknown-unknown)
    unset RUSTFLAGS
    file=probe.wasm; map=-Map= ;;
  *) exit 1 ;;
esac
tmp=$(mktemp -d "${TMPDIR:-$PWD}/hayro-size.XXXXXXXX")
export CARGO_TARGET_DIR="$tmp/target"
for rev in HEAD^ HEAD; do
  d="$tmp/$(git rev-parse --short=8 "$rev")"
  mkdir "$d"
  git archive "$rev" | tar -x -C "$d"
  mkdir -p "$d/probe/src"
  cp "$d/Cargo.lock" "$d/probe/"
  cat > "$d/probe/Cargo.toml" <<'TOML'
[workspace]
[package]
name = "probe"
version = "0.1.0"
edition = "2024"
[dependencies]
hayro = { path = "../hayro" }
[lib]
crate-type = ["cdylib"]
[profile.release]
lto = "fat"
codegen-units = 1
strip = true
TOML
  cat > "$d/probe/src/lib.rs" <<'RS'
use hayro::{hayro_syntax::Pdf, render};
#[unsafe(no_mangle)]
pub unsafe extern "C" fn rgba(src: *const u8, len: usize, dst: *mut u8, cap: usize) -> u64 {
    let bytes = unsafe { std::slice::from_raw_parts(src, len) };
    let Ok(pdf) = Pdf::new(bytes.to_vec()) else { return 0 };
    let Some(page) = pdf.pages().first() else { return 0 };
    let pixmap = render(page, &Default::default(), &Default::default(),
                        &Default::default(), &Default::default());
    let data = pixmap.data_as_u8_slice();
    if data.len() <= cap {
        unsafe { std::ptr::copy_nonoverlapping(data.as_ptr(), dst, data.len()) };
    }
    (u64::from(pixmap.width()) << 32) | u64::from(pixmap.height())
}
RS
  cargo rustc --manifest-path "$d/probe/Cargo.toml" --lib --release --target "$t" -- -C "link-arg=${map}$d/probe.map"
  f="$CARGO_TARGET_DIR/$t/release/$file"
  echo "$t $rev"
  wc -c < "$f"
  gzip -9cn < "$f" | wc -c
  brotli -q 11 -c < "$f" | wc -c
done
