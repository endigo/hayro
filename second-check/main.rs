use hayro::hayro_interpret::{InterpreterSettings, TransformExt};
use hayro::hayro_syntax::Pdf;
use hayro::vello_cpu::{Pixmap, RenderContext, Resources, color::palette::css::WHITE};
use hayro::{PixmapSettings, RenderCache, RenderSettings, render, render_into};
use hayro::kurbo::Affine;
use std::hash::{DefaultHasher, Hasher};
use std::time::Instant;

fn window(ctx: &mut RenderContext) -> Pixmap {
    ctx.flush();
    let mut out = Pixmap::new(ctx.width(), ctx.height());
    ctx.render_with(&mut out, &mut Resources::default(), Default::default());
    out
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let runs: usize = args[2].parse().unwrap();
    let bytes = std::fs::read(&args[1]).unwrap();
    let mut best = [f64::MAX; 4];
    let mut hash = DefaultHasher::new();
    for run in 0..runs {
        let mut ms = [0.0; 4];
        let data = bytes.clone();
        let start = Instant::now();
        let pdf = Pdf::new(data).unwrap();
        let page = &pdf.pages()[0];
        let cache = RenderCache::default();
        let (settings, options) = (InterpreterSettings::default(), RenderSettings::default());
        let (w, h) = page.render_dimensions();
        let scale = (1080.0 / w).min(2200.0 / h);
        let pixmap = PixmapSettings { x_scale: scale, y_scale: scale, bg_color: WHITE };
        let first = render(page, &cache, &settings, &options, &pixmap);
        ms[0] = start.elapsed().as_secs_f64() * 1e3;
        let start = Instant::now();
        let again = render(page, &cache, &settings, &options, &pixmap);
        ms[1] = start.elapsed().as_secs_f64() * 1e3;
        let zoom = f64::from(scale) * 2.5;
        let (zw, zh) = (f64::from(w) * zoom, f64::from(h) * zoom);
        let (tw, th) = (zw.min(1080.0) as u16, zh.min(2200.0) as u16);
        let base = page.initial_transform(true).to_kurbo();
        let mut draw = |x: f64, y: f64, w: u16, h: u16| {
            let mut ctx = RenderContext::new(w, h);
            render_into(page, &cache, &settings, &options, &mut ctx,
                Affine::translate((-x, -y)) * Affine::scale(zoom) * base);
            window(&mut ctx)
        };
        let start = Instant::now();
        let zoomed = draw(((zw - f64::from(tw)) / 2.0).floor(), ((zh - f64::from(th)) / 2.0).floor(), tw, th);
        ms[2] = start.elapsed().as_secs_f64() * 1e3;
        let start = Instant::now();
        let mut tiles = Vec::new();
        for ty in 0..4 {
            for tx in 0..3 {
                tiles.push(draw(f64::from(tx) * 512.0, f64::from(ty) * 512.0, 512, 512));
            }
        }
        ms[3] = start.elapsed().as_secs_f64() * 1e3;
        if run == 0 {
            for p in [&first, &again, &zoomed].into_iter().chain(&tiles) {
                hash.write(p.data_as_u8_slice());
            }
        }
        for (b, m) in best.iter_mut().zip(ms) { *b = b.min(m); }
    }
    println!("{:016x} {:.4} {:.4} {:.4} {:.4}", hash.finish(), best[0], best[1], best[2], best[3]);
}
