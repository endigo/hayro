use hayro::hayro_interpret::{InterpreterSettings, util::TransformExt};
use hayro::hayro_syntax::{Pdf, page::Page};
use hayro::kurbo::Affine;
use hayro::vello_cpu::{Pixmap, RenderContext, Resources};
use hayro::{PixmapSettings, RenderCache, RenderSettings, render, render_into};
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

fn window<'a>(
    page: &'a Page<'a>,
    cache: &RenderCache<'a>,
    settings: &InterpreterSettings,
    size: u16,
    scale: f64,
    x: f64,
    y: f64,
) -> Pixmap {
    let mut ctx = RenderContext::new(size, size);
    let m = Affine::translate((-x, -y))
        * Affine::scale(scale)
        * page.initial_transform(true).to_kurbo();
    render_into(
        page,
        cache,
        settings,
        &RenderSettings::default(),
        &mut ctx,
        m,
    );
    ctx.flush();
    let mut out = Pixmap::new(size, size);
    ctx.render(&mut out, &mut Resources::default());
    out
}

#[inline(never)]
fn zoom<'a>(page: &'a Page<'a>, cache: &RenderCache<'a>, settings: &InterpreterSettings) -> Pixmap {
    let s = scale(page, 3072.) as f64;
    let (w, h) = page.render_dimensions();
    window(
        page,
        cache,
        settings,
        768,
        s,
        w as f64 * s * 0.5 - 384.,
        h as f64 * s * 0.5 - 384.,
    )
}

fn digest(out: &Pixmap) -> String {
    let hash = Sha256::digest(out.data_as_u8_slice());
    format!("{}x{}:{:02x?}", out.width(), out.height(), hash.as_slice())
}

fn done(out: Pixmap, check: bool, key: &str) {
    if check {
        println!("{key} {}", digest(&out));
    }
    drop(black_box(out));
}

fn peak() -> i64 {
    unsafe {
        let mut usage = std::mem::zeroed();
        assert_eq!(libc::getrusage(libc::RUSAGE_SELF, &mut usage), 0);
        usage.ru_maxrss
    }
}

fn run(data: &Arc<Vec<u8>>, mode: &str) {
    let check = mode == "pixels";
    let start = Instant::now();
    let pdf = Pdf::new(data.clone()).unwrap();
    let cache = RenderCache::new();
    let settings = InterpreterSettings::default();
    let pages = pdf.pages();
    let page = &pages[0];
    let p = full(page, &cache, &settings);
    let first = start.elapsed().as_nanos();
    done(p, check, "0:first");
    if mode == "profile-first" {
        return;
    }
    if mode == "profile-zoom" {
        for _ in 0..5 {
            black_box(zoom(page, &cache, &settings));
        }
        return;
    }
    let t = Instant::now();
    let p = full(page, &cache, &settings);
    let second = t.elapsed().as_nanos();
    done(p, check, "0:second");
    let mut next = 0;
    if let Some(p2) = pages.get(1) {
        let t = Instant::now();
        let p = full(p2, &cache, &settings);
        next = t.elapsed().as_nanos();
        done(p, check, "1:next");
    }
    let t = Instant::now();
    let p = zoom(page, &cache, &settings);
    let zoomed = t.elapsed().as_nanos();
    done(p, check, "0:zoom");
    let (w, h) = page.render_dimensions();
    let s = scale(page, 1536.);
    let nx = ((w * s / 512.).ceil() as u16).min(3);
    let ny = ((h * s / 512.).ceil() as u16).min(3);
    let t = Instant::now();
    for y in 0..ny {
        for x in 0..nx {
            let p = window(
                page,
                &cache,
                &settings,
                512,
                s as f64,
                (512 * x) as f64,
                (512 * y) as f64,
            );
            if check {
                println!("0:tile{x},{y} {}", digest(&p));
            }
            drop(black_box(p));
        }
    }
    let tiles = t.elapsed().as_nanos();
    if !check {
        println!(
            "{first},{second},{next},{zoomed},{tiles},{},{},{}",
            peak(),
            pages.len(),
            nx * ny
        );
    }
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
            run(data, mode);
        }
        if !mode.starts_with("profile-") {
            break;
        }
    }
}
