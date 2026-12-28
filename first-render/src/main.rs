use hayro::hayro_interpret::InterpreterSettings;
use hayro::hayro_syntax::{Pdf, page::Page};

use hayro::vello_cpu::Pixmap;
use hayro::{PixmapSettings, RenderCache, RenderSettings, render};
use sha2::{Digest, Sha256};
use std::{env, fs, hint::black_box, sync::Arc, time::Instant};

fn scale(page: &Page<'_>, edge: f32) -> f32 {
    let (w, h) = page.render_dimensions();
    edge / w.max(h).max(1.)
}

#[inline(never)]
fn full<'a>(page: &'a Page<'a>, cache: &RenderCache<'a>, settings: &InterpreterSettings) -> Pixmap {
    let s = scale(page, 1024.);
    render(
        page,
        cache,
        settings,
        &RenderSettings::default(),
        &PixmapSettings {
            x_scale: s,
            y_scale: s,
            ..Default::default()
        },
    )
}

fn digest(out: &Pixmap) -> String {
    let hash = Sha256::digest(out.data_as_u8_slice());
    format!("{}x{}:{:02x?}", out.width(), out.height(), hash.as_slice())
}

fn peak() -> i64 {
    unsafe {
        let mut usage = std::mem::zeroed();
        assert_eq!(libc::getrusage(libc::RUSAGE_SELF, &mut usage), 0);
        usage.ru_maxrss
    }
}

#[inline(never)]
fn first(data: &Arc<Vec<u8>>, mode: &str) {
    let start = Instant::now();
    let pdf = Pdf::new(data.clone()).unwrap();
    let cache = RenderCache::new();
    let settings = InterpreterSettings::default();
    let pages = pdf.pages();
    let page = &pages[0];
    let pixmap = full(page, &cache, &settings);
    let elapsed = start.elapsed().as_nanos();
    if mode == "pixels" {
        println!("0 {}", digest(&pixmap));
    }
    if mode == "bench" {
        println!("{elapsed},{}", peak());
    }
    drop(black_box(pixmap));
}

fn suite(args: &[String]) {
    let data = fs::read(&args[0]).unwrap();
    let pdf = Pdf::new_with_password(data, &args[1]).unwrap();
    let cache = RenderCache::new();
    let settings = InterpreterSettings::default();
    let opts = RenderSettings {
        aliasing_threshold: args[4].parse().ok(),
        ..Default::default()
    };
    let first: usize = args[2].parse().unwrap();
    let last: usize = args[3].parse().unwrap();
    for (i, page) in pdf
        .pages()
        .iter()
        .enumerate()
        .skip(first)
        .take(last + 1 - first)
    {
        let p = render(page, &cache, &settings, &opts, &PixmapSettings::default());
        println!("{i} {}", digest(&p));
    }
}

fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    let mode = args[0].as_str();
    if mode == "suite" {
        return suite(&args[1..]);
    }
    let files: Vec<_> = args[1..]
        .iter()
        .map(|p| Arc::new(fs::read(p).unwrap()))
        .collect();
    loop {
        for data in &files {
            if mode == "profile" {
                let t = Instant::now();
                while t.elapsed().as_millis() < 150 {
                    first(data, &mode);
                }
            } else {
                first(data, &mode);
            }
        }
        if mode != "profile" && mode != "weighted" {
            break;
        }
    }
}
