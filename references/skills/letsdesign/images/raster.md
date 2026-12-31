# Raster

`raster.md` holds the image model and the pixel operations every other image
file builds on: decode, crop, resize, fit, blit, fill, stroke, and label.

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/comp/src/raster.rs`, `crates/comp/src/png_io.rs`,
`crates/comp/src/jsnum.rs`, `crates/comp/src/lib.rs`.

## When to use

Use this file whenever a comp, a build, or a plate is read or changed at the
pixel level. Every image method in `metrics.md`, `fonts.md`, `comp.md`,
`production.md`, `hero.md`, and `source-pixels.md` assumes this model.

Do not use it for a browser screenshot. That is `screenshots.md`. Do not use it
to draw the page. It is a measurement and annotation toolkit, not a renderer.

## The image model

An image is a small struct with three fields:

| Field | Type | Rule |
|---|---|---|
| `width` | integer | Pixels per row. At least 1. |
| `height` | integer | Rows. At least 1. |
| `data` | bytes | Red, Green, Blue, Alpha (RGBA) 8-bit. Length is `width * height * 4`. |

Pixel `(x, y)` lives at `data[(y * width + x) * 4 .. + 4]`. The channels are in
the order red, green, blue, alpha. Alpha is `255` for fully opaque and `0` for
fully transparent.

### Number semantics

The source reimplements JavaScript number rules, and every image file inherits
them:

- `round(x)` is `Math.round`: `floor(x + 0.5)`. Half rounds toward positive
  infinity. `round(2.5)` is `3` and `round(-0.5)` is `0`.
- A store into an 8-bit channel truncates toward zero and wraps modulo 256.
  `254.9` stores as `254` and `256.0` stores as `0`.
- `to_fixed(v, n)` and `round_fixed(v, n)` round like `Number.toFixed`: exact
  decimal expansion, half-up on the remainder.
- `to_hex([r, g, b])` returns `#rrggbb` with each byte clamped to 0 through 255
  and padded to two hex digits.

## Decode and encode

Use the library codecs. Do not write a PNG decoder.

### Library contract: `png` 0.18

The crate is `png = "0.18"` (locked `0.18.1`, in `crates/comp/Cargo.toml`).
It owns the Portable Network Graphics (PNG) codec. The 8-byte signature is
`89 50 4E 47 0D 0A 1A 0A`. The source checks the signature before it calls the
crate. A buffer without the signature is an error.

Decode calls (`crates/comp/src/png_io.rs:32-53`):

```rust
let mut dec = png::Decoder::new(Cursor::new(buf));
dec.set_transformations(png::Transformations::EXPAND | png::Transformations::STRIP_16);
let mut reader = dec.read_info()?;
let bufsize = reader.output_buffer_size().ok_or("png: image too large")?;
let mut raw = vec![0u8; bufsize];
let info = reader.next_frame(&mut raw)?;
let (w, h) = (info.width as usize, info.height as usize);
raw.truncate(info.buffer_size());
```

- `EXPAND` turns palette entries into RGB, sub-8-bit gray into 8-bit, and
  `tRNS` transparency into alpha.
- `STRIP_16` turns 16-bit samples into 8-bit. It keeps the high byte.

The crate returns `info.color_type`. The source then maps that type to RGBA8
with `to_rgba8` (`crates/comp/src/png_io.rs:55-98`, in Embedded source). The
map is:

| `png::ColorType` | Reduction |
|---|---|
| `Rgba` | Copied. |
| `Rgb` | Alpha set to 255. |
| `GrayscaleAlpha` | Gray broadcast to red, green, and blue. The second byte becomes alpha. |
| `Grayscale` | Gray broadcast, alpha 255. |
| `Indexed` | Gray broadcast, alpha 255. `EXPAND` normally removes this type. |

`tEXt` chunks return as a text map. The source reads
`reader.info().uncompressed_latin1_text` and keeps the first value for each
keyword.

Encode calls (`crates/comp/src/png_io.rs:101-122`):

```rust
let mut enc = png::Encoder::new(&mut out, img.width as u32, img.height as u32);
enc.set_color(png::ColorType::Rgba);
enc.set_depth(png::BitDepth::Eight);
for (k, v) in text { let _ = enc.add_text_chunk(k.clone(), v.clone()); }
let mut writer = enc.write_header()?;
writer.write_image_data(&img.data)?;
```

`encode_png` writes 8-bit RGBA and accepts optional `tEXt` key and value pairs.
The deflate stream is the crate's own. Byte-for-byte parity with the old
JavaScript encoder is not a goal. The test is that decode after encode returns
the same pixels.

### Library contract: `image` 0.25

The crate is `image = "0.25"` (locked `0.25.10`), with
`default-features = false` and the `jpeg`, `gif`, and `webp` features. It owns
the other decoders: Joint Photographic Experts Group (JPEG), Graphics
Interchange Format (GIF), and WebP. AVIF is deferred.

Generic decode calls (`crates/comp/src/png_io.rs:139-146`):

```rust
let rgba = image::load_from_memory(bytes)?.to_rgba8();
let (width, height) = (rgba.width() as usize, rgba.height() as usize);
Image { width, height, data: rgba.into_raw() }
```

Review-image decode calls (`crates/comp/src/png_io.rs:150-173`):

```rust
let format = image::guess_format(bytes)?;
let reader = image::ImageReader::with_format(Cursor::new(bytes), format);
let (width, height) = reader.into_dimensions()?;
let rgba = image::load_from_memory_with_format(bytes, format)?.to_rgba8();
```

A review image must be a static PNG, WebP, or JPEG. The source rejects an
animated WebP. It calls `image::codecs::webp::WebPDecoder::new(...)` and
`decoder.has_animation()`. It rejects an image above 32 megapixels.

Always decode from the file's own bytes. Never reuse a stale converted copy. An
edited source must never be shadowed by an older conversion.

A checksum helper exists for parity tests: CRC-32 (Cyclic Redundancy Check)
with polynomial `0xEDB88320`, over bytes or over little-endian 32-bit floats
(`crates/comp/src/lib.rs:27-54`).

## Crop and resize

```text
crop(img, x, y, w, h)   -> Image
resize(img, w, h)       -> Image
fit(img, maxW, maxH, allowUpscale=false) -> Image
```

### Steps for crop

1. Round `x`, `y`, `w`, and `h`.
2. Clamp the rectangle to the image bounds so it never goes negative.
3. Copy the rows that remain. A zero-size result keeps at least 1 pixel in each
   axis.

### Steps for resize

1. Round the target width and height up to at least 1 each.
2. If the target equals the source size, return a clone.
3. Compute the scale: `sx = srcW / dstW`, `sy = srcH / dstH`.
4. When both scales are at least 1, shrink with area averaging. Each output
   pixel averages every source pixel whose box it covers, per channel, then
   stores the rounded mean.
5. Otherwise grow with bilinear sampling. For each output pixel, map its center
   back with `fx = (x + 0.5) * sx - 0.5` (clamped to the last pixel), and mix
   the four nearest source pixels per channel.

### Fit

`fit` scales by `s = min(maxW / w, maxH / h)`. When `s >= 1` and upscaling is
not allowed, it returns a clone. Otherwise it resizes by `s`.

## Composite and draw

```text
blit(dst, src, x, y)                 -> alpha-composites src over dst
fill_rect(img, x, y, w, h, rgba)     -> alpha fill inside a clamped box
stroke_rect(img, x, y, w, h, rgba, thickness=2) -> four fills around the edge
```

`blit` uses source-over compositing. A fully opaque source pixel replaces the
destination. A transparent one leaves it. A partial one mixes per channel with
the standard source-over formula and stores the resulting alpha.

`fill_rect` does NOT use source-over. Let `a = rgba[3] / 255`.

- When `a >= 1.0`, the fill overwrites the pixel. Red, green, and blue become
  the fill values. Alpha becomes `255`.
- When `a < 1.0`, each red, green, and blue channel lerps toward the fill value:
  `data[c] = rgba[c] * a + data[c] * (1 - a)`. Alpha becomes
  `max(old_alpha, a * 255)`. There is no premultiply or unpremultiply step, so
  this is a plain paint blend, not source-over.

`stroke_rect` calls `fill_rect` four times, for the top, bottom, left, and right
edges. It therefore inherits the same overwrite or lerp-max-alpha rule. The
default thickness is 2 pixels.

## Labels

The label code is custom. It is not a library. The toolkit ships a 5 by 7
bitmap font for annotation only.

```text
text_width(text, scale=2)            -> char_count * 6 * scale
draw_text(img, text, x, y, rgba, scale=2) -> draws uppercase text, returns advance
draw_label(img, text, x, y, fg, bg, scale=2, pad=4) -> background plus text, returns {w, h}
```

### Label geometry

The source is `crates/comp/src/raster.rs:218-262`. The formulas are:

- Text width: `char_count * 6 * scale`. Every character takes 6 columns times
  the scale, including a space.
- Glyph scale: each ink cell is a `scale` by `scale` square. A set bit at row
  `r` and column `c` fills `rect(x = cx + c * scale, y = y + r * scale,
  w = scale, h = scale)`.
- Text origin: `cx = round(x)`. The `y` origin is not rounded here.
  `fill_rect` rounds it when it clamps the box. Each character advances `cx`
  by `6 * scale`. The function returns `cx - x` after the last advance.
- Label box: `w = text_width(text, scale) + 2 * pad` and
  `h = 7 * scale + 2 * pad`. The box starts at `(x, y)`. The background fill
  uses that box. The text origin is `(x + pad, y + pad)`.
- The default scale is 2 and the default padding is 4.

`draw_text` uppercases every character with the Unicode uppercase rule. It
draws an unknown character as a question mark. The glyph set covers A through
Z, 0 through 9, and the characters space, period, colon, hyphen, slash,
percent, parentheses, hash, underscore, question mark, equals, plus, and comma.
This font is for diff sheets and grid labels, never for production lettering.

```rust
// crates/comp/src/raster.rs:218-262 — text_width, draw_text, draw_label
pub fn text_width(text: &str, scale: f64) -> f64 {
    text.chars().count() as f64 * 6.0 * scale
}

pub fn draw_text(img: &mut Image, text: &str, x: f64, y: f64, rgba: [f64; 4], scale: f64) -> f64 {
    let mut cx = round(x);
    for ch in text.to_uppercase().chars() {
        let g = glyph(ch);
        for r in 0..7usize {
            let row = g[r].as_bytes();
            for c in 0..5usize {
                if row[c] == b'1' {
                    fill_rect(img, cx + c as f64 * scale, y + r as f64 * scale, scale, scale, rgba);
                }
            }
        }
        cx += 6.0 * scale;
    }
    cx - x
}

pub struct LabelSize {
    pub w: f64,
    pub h: f64,
}

pub fn draw_label(
    img: &mut Image,
    text: &str,
    x: f64,
    y: f64,
    fg: [f64; 4],
    bg: [f64; 4],
    scale: f64,
    pad: f64,
) -> LabelSize {
    let w = text_width(text, scale) + pad * 2.0;
    let h = 7.0 * scale + pad * 2.0;
    fill_rect(img, x, y, w, h, bg);
    draw_text(img, text, x + pad, y + pad, fg, scale);
    LabelSize { w, h }
}
```

`glyph(ch)` returns the 7-row bit table below. An unknown character returns
the question mark row.

### The 5 by 7 glyph table

Each glyph has 7 rows. Each row has 5 bits. A `1` bit is ink and a `0` bit is
empty. Any character not in the table draws the question mark glyph.

```text
A  01110 10001 10001 11111 10001 10001 10001
B  11110 10001 10001 11110 10001 10001 11110
C  01110 10001 10000 10000 10000 10001 01110
D  11110 10001 10001 10001 10001 10001 11110
E  11111 10000 10000 11110 10000 10000 11111
F  11111 10000 10000 11110 10000 10000 10000
G  01110 10001 10000 10111 10001 10001 01111
H  10001 10001 10001 11111 10001 10001 10001
I  11111 00100 00100 00100 00100 00100 11111
J  00111 00010 00010 00010 00010 10010 01100
K  10001 10010 10100 11000 10100 10010 10001
L  10000 10000 10000 10000 10000 10000 11111
M  10001 11011 10101 10101 10001 10001 10001
N  10001 10001 11001 10101 10011 10001 10001
O  01110 10001 10001 10001 10001 10001 01110
P  11110 10001 10001 11110 10000 10000 10000
Q  01110 10001 10001 10001 10101 10010 01101
R  11110 10001 10001 11110 10100 10010 10001
S  01111 10000 10000 01110 00001 00001 11110
T  11111 00100 00100 00100 00100 00100 00100
U  10001 10001 10001 10001 10001 10001 01110
V  10001 10001 10001 10001 10001 01010 00100
W  10001 10001 10001 10101 10101 10101 01010
X  10001 10001 01010 00100 01010 10001 10001
Y  10001 10001 01010 00100 00100 00100 00100
Z  11111 00001 00010 00100 01000 10000 11111
0  01110 10001 10011 10101 11001 10001 01110
1  00100 01100 00100 00100 00100 00100 01110
2  01110 10001 00001 00010 00100 01000 11111
3  11110 00001 00001 01110 00001 00001 11110
4  00010 00110 01010 10010 11111 00010 00010
5  11111 10000 11110 00001 00001 10001 01110
6  00110 01000 10000 11110 10001 10001 01110
7  11111 00001 00010 00100 01000 01000 01000
8  01110 10001 10001 01110 10001 10001 01110
9  01110 10001 10001 01111 00001 00010 01100
space 00000 00000 00000 00000 00000 00000 00000
.  00000 00000 00000 00000 00000 01100 01100
:  00000 01100 01100 00000 01100 01100 00000
-  00000 00000 00000 11111 00000 00000 00000
/  00001 00010 00010 00100 01000 01000 10000
%  11001 11010 00010 00100 01000 01011 10011
(  00010 00100 01000 01000 01000 00100 00010
)  01000 00100 00010 00010 00010 00100 01000
#  01010 01010 11111 01010 11111 01010 01010
_  00000 00000 00000 00000 00000 00000 11111
?  01110 10001 00001 00010 00100 00000 00100
=  00000 00000 11111 00000 11111 00000 00000
+  00000 00100 00100 11111 00100 00100 00000
,  00000 00000 00000 00000 01100 00100 01000
```

## Invariants

- One pixel is 4 bytes, always in red, green, blue, alpha order.
- Shrink with area averaging, grow with bilinear. Never swap them.
- `fill_rect` is not source-over. At full alpha it overwrites. Below full alpha
  it lerps red, green, and blue and keeps the larger alpha.
- Crop clamps to the image. It never reads outside the buffer.
- Decode from the file's own bytes. Never trust a cached conversion.
- Use the `png` 0.18 and `image` 0.25 crates. Do not write a codec.
- A label is annotation. It never replaces a measured value.

## Evidence

Keep the source dimensions and the output dimensions beside every operation.
For a decode, record the file path, the format, and the text map when the PNG
carries one. For a resize or crop, record the input rectangle or scale and the
output size.

## Report shape

When a raster operation is reported, put the numbers in the `images` object of
the common envelope from `../checks/README.md`:

```json
{
  "check": "raster-resize",
  "surface": "image",
  "target": "build/hero.png",
  "status": "pass",
  "inputs": {
    "source": "comps/approved.png",
    "sourceSize": "1536x1024",
    "operation": "resize",
    "scale": {"x": 0.5, "y": 0.5}
  },
  "evidence": {
    "output": "review/resized.png"
  },
  "images": {
    "width": 768,
    "height": 512,
    "method": "area-average"
  }
}
```

## Embedded source

The decisive pixel operations. The path and the line range name the source.
`u8w` stores a number into an 8-bit channel (truncate toward zero, wrap modulo
256) and `round` is `Math.round`. The `Image` struct is `{ width, height, data
}` with RGBA8 `data` of length `width * height * 4`.

```rust
// crates/comp/src/raster.rs:48-141 — clamp_rect, crop, resize, fit
pub fn clamp_rect(img: &Image, x: f64, y: f64, w: f64, h: f64) -> Rect {
    let iw = img.width as f64;
    let ih = img.height as f64;
    let x0 = 0f64.max(iw.min(round(x)));
    let y0 = 0f64.max(ih.min(round(y)));
    let x1 = x0.max(iw.min(round(x + w)));
    let y1 = y0.max(ih.min(round(y + h)));
    Rect { x: x0 as usize, y: y0 as usize, w: (x1 - x0) as usize, h: (y1 - y0) as usize }
}

/// JS: crop(img, x, y, w, h).
pub fn crop(img: &Image, x: f64, y: f64, w: f64, h: f64) -> Image {
    let r = clamp_rect(img, x, y, w, h);
    let mut out = Image::new(r.w.max(1), r.h.max(1));
    for yy in 0..r.h {
        let src = ((r.y + yy) * img.width + r.x) * 4;
        let dst = yy * out.width * 4;
        out.data[dst..dst + r.w * 4].copy_from_slice(&img.data[src..src + r.w * 4]);
    }
    out
}

/// JS: resize(img, width, height). Area averaging shrinking, bilinear growing.
pub fn resize(img: &Image, width: f64, height: f64) -> Image {
    let width = (1f64.max(round(width))) as usize;
    let height = (1f64.max(round(height))) as usize;
    if width == img.width && height == img.height {
        return img.clone();
    }
    let mut out = Image::new(width, height);
    let sx = img.width as f64 / width as f64;
    let sy = img.height as f64 / height as f64;
    if sx >= 1.0 && sy >= 1.0 {
        for y in 0..height {
            let y0 = (y as f64 * sy).floor() as usize;
            let y1 = (img.height).min((y0 + 1).max(((y + 1) as f64 * sy).floor() as usize));
            for x in 0..width {
                let x0 = (x as f64 * sx).floor() as usize;
                let x1 = (img.width).min((x0 + 1).max(((x + 1) as f64 * sx).floor() as usize));
                let (mut r, mut g, mut b, mut a) = (0f64, 0f64, 0f64, 0f64);
                let mut n = 0f64;
                for yy in y0..y1 {
                    let mut p = (yy * img.width + x0) * 4;
                    for _xx in x0..x1 {
                        r += img.data[p] as f64;
                        g += img.data[p + 1] as f64;
                        b += img.data[p + 2] as f64;
                        a += img.data[p + 3] as f64;
                        n += 1.0;
                        p += 4;
                    }
                }
                let o = (y * width + x) * 4;
                out.data[o] = u8w(r / n);
                out.data[o + 1] = u8w(g / n);
                out.data[o + 2] = u8w(b / n);
                out.data[o + 3] = u8w(a / n);
            }
        }
        return out;
    }
    for y in 0..height {
        let fy = ((img.height - 1) as f64).min((y as f64 + 0.5) * sy - 0.5);
        let y0 = 0f64.max(fy.floor()) as usize;
        let y1 = (img.height - 1).min(y0 + 1);
        let wy = fy - y0 as f64;
        for x in 0..width {
            let fx = ((img.width - 1) as f64).min((x as f64 + 0.5) * sx - 0.5);
            let x0 = 0f64.max(fx.floor()) as usize;
            let x1 = (img.width - 1).min(x0 + 1);
            let wx = fx - x0 as f64;
            let o = (y * width + x) * 4;
            for c in 0..4 {
                let p00 = img.data[(y0 * img.width + x0) * 4 + c] as f64;
                let p10 = img.data[(y0 * img.width + x1) * 4 + c] as f64;
                let p01 = img.data[(y1 * img.width + x0) * 4 + c] as f64;
                let p11 = img.data[(y1 * img.width + x1) * 4 + c] as f64;
                let v = (p00 * (1.0 - wx) + p10 * wx) * (1.0 - wy)
                    + (p01 * (1.0 - wx) + p11 * wx) * wy;
                out.data[o + c] = u8w(v);
            }
        }
    }
    out
}

/// JS: fit(img, maxW, maxH, allowUpscale=false).
pub fn fit(img: &Image, max_w: f64, max_h: f64, allow_upscale: bool) -> Image {
    let s = (max_w / img.width as f64).min(max_h / img.height as f64);
    if s >= 1.0 && !allow_upscale {
        return img.clone();
    }
    resize(img, img.width as f64 * s, img.height as f64 * s)
}
```

```rust
// crates/comp/src/raster.rs:144-180 — blit (source-over compositing)
pub fn blit(dst: &mut Image, src: &Image, x: f64, y: f64) {
    let x = round(x) as i64;
    let y = round(y) as i64;
    for yy in 0..src.height as i64 {
        let dy = y + yy;
        if dy < 0 || dy >= dst.height as i64 {
            continue;
        }
        for xx in 0..src.width as i64 {
            let dx = x + xx;
            if dx < 0 || dx >= dst.width as i64 {
                continue;
            }
            let s = ((yy as usize) * src.width + xx as usize) * 4;
            let d = ((dy as usize) * dst.width + dx as usize) * 4;
            let a = src.data[s + 3] as f64 / 255.0;
            if a >= 1.0 {
                dst.data[d] = src.data[s];
                dst.data[d + 1] = src.data[s + 1];
                dst.data[d + 2] = src.data[s + 2];
                dst.data[d + 3] = 255;
                continue;
            }
            if a <= 0.0 {
                continue;
            }
            let da = dst.data[d + 3] as f64 / 255.0;
            let oa = a + da * (1.0 - a);
            for c in 0..3 {
                let v = (src.data[s + c] as f64 * a + dst.data[d + c] as f64 * da * (1.0 - a))
                    / if oa != 0.0 { oa } else { 1.0 };
                dst.data[d + c] = u8w(v);
            }
            dst.data[d + 3] = u8w(oa * 255.0);
        }
    }
}
```

```rust
// crates/comp/src/raster.rs:182-216 — fill_rect and stroke_rect
pub fn fill_rect(img: &mut Image, x: f64, y: f64, w: f64, h: f64, rgba: [f64; 4]) {
    let r = clamp_rect(img, x, y, w, h);
    let a = rgba[3] / 255.0;
    for yy in r.y..r.y + r.h {
        for xx in r.x..r.x + r.w {
            let o = (yy * img.width + xx) * 4;
            if a >= 1.0 {
                img.data[o] = u8w(rgba[0]);
                img.data[o + 1] = u8w(rgba[1]);
                img.data[o + 2] = u8w(rgba[2]);
                img.data[o + 3] = 255;
            } else {
                for c in 0..3 {
                    img.data[o + c] = u8w(rgba[c] * a + img.data[o + c] as f64 * (1.0 - a));
                }
                img.data[o + 3] = u8w((img.data[o + 3] as f64).max(a * 255.0));
            }
        }
    }
}

pub fn stroke_rect(img: &mut Image, x: f64, y: f64, w: f64, h: f64, rgba: [f64; 4], thickness: f64) {
    fill_rect(img, x, y, w, thickness, rgba);
    fill_rect(img, x, y + h - thickness, w, thickness, rgba);
    fill_rect(img, x, y, thickness, h, rgba);
    fill_rect(img, x + w - thickness, y, thickness, h, rgba);
}
```

```rust
// crates/comp/src/png_io.rs:32-53 — decode_png (png 0.18)
pub fn decode_png(buf: &[u8]) -> Result<Decoded, String> {
    if !is_png(buf) {
        return Err("png: not a PNG (bad signature)".into());
    }
    let mut dec = png::Decoder::new(Cursor::new(buf));
    dec.set_transformations(png::Transformations::EXPAND | png::Transformations::STRIP_16);
    let mut reader = dec.read_info().map_err(|e| format!("png: {e}"))?;
    let bufsize = reader.output_buffer_size().ok_or("png: image too large")?;
    let mut raw = vec![0u8; bufsize];
    let info = reader.next_frame(&mut raw).map_err(|e| format!("png: {e}"))?;
    let (w, h) = (info.width as usize, info.height as usize);
    raw.truncate(info.buffer_size());
    let data = to_rgba8(&raw, w, h, info.color_type);

    let mut text = HashMap::new();
    for c in &reader.info().uncompressed_latin1_text {
        text.entry(c.keyword.clone()).or_insert_with(|| c.text.clone());
    }
    Ok(Decoded { image: Image { width: w, height: h, data }, text })
}
```

```rust
// crates/comp/src/png_io.rs:55-98 — to_rgba8 (png color type to RGBA8)
fn to_rgba8(raw: &[u8], w: usize, h: usize, ct: png::ColorType) -> Vec<u8> {
    let n = w * h;
    let mut out = vec![0u8; n * 4];
    match ct {
        png::ColorType::Rgba => out.copy_from_slice(&raw[..n * 4]),
        png::ColorType::Rgb => {
            for i in 0..n {
                out[i * 4] = raw[i * 3];
                out[i * 4 + 1] = raw[i * 3 + 1];
                out[i * 4 + 2] = raw[i * 3 + 2];
                out[i * 4 + 3] = 255;
            }
        }
        png::ColorType::GrayscaleAlpha => {
            for i in 0..n {
                let v = raw[i * 2];
                out[i * 4] = v;
                out[i * 4 + 1] = v;
                out[i * 4 + 2] = v;
                out[i * 4 + 3] = raw[i * 2 + 1];
            }
        }
        png::ColorType::Grayscale => {
            for i in 0..n {
                let v = raw[i];
                out[i * 4] = v;
                out[i * 4 + 1] = v;
                out[i * 4 + 2] = v;
                out[i * 4 + 3] = 255;
            }
        }
        png::ColorType::Indexed => {
            // EXPAND removes Indexed; kept for completeness.
            for i in 0..n {
                let v = raw[i];
                out[i * 4] = v;
                out[i * 4 + 1] = v;
                out[i * 4 + 2] = v;
                out[i * 4 + 3] = 255;
            }
        }
    }
    out
}
```

```rust
// crates/comp/src/png_io.rs:101-122 — encode_png (png 0.18)
pub fn encode_png(img: &Image, text: &[(String, String)]) -> Result<Vec<u8>, String> {
    if img.data.len() != img.width * img.height * 4 {
        return Err(format!(
            "png: data length {} != {}x{}x4",
            img.data.len(),
            img.width,
            img.height
        ));
    }
    let mut out = Vec::new();
    {
        let mut enc = png::Encoder::new(&mut out, img.width as u32, img.height as u32);
        enc.set_color(png::ColorType::Rgba);
        enc.set_depth(png::BitDepth::Eight);
        for (k, v) in text {
            let _ = enc.add_text_chunk(k.clone(), v.clone());
        }
        let mut writer = enc.write_header().map_err(|e| format!("png: {e}"))?;
        writer.write_image_data(&img.data).map_err(|e| format!("png: {e}"))?;
    }
    Ok(out)
}
```

### Portable algorithm

1. Decode: for a PNG, call the `png` 0.18 decoder with `EXPAND | STRIP_16`.
   Read one frame. Map `info.color_type` to RGBA8 with the table above. For
   JPEG, GIF, or WebP, call `image` 0.25 `load_from_memory(...).to_rgba8()`.
   Never write a codec.
2. Pixel `(x, y)` lives at `data[(y * width + x) * 4 .. + 4]`, red, green,
   blue, alpha order.
3. Crop: round the rectangle, clamp it to the image bounds, copy the rows that
   remain, and keep at least 1 pixel in each axis.
4. Resize: round the target size up to at least 1 each. When both scales are
   at least 1, area-average every source pixel whose box the output pixel
   covers, per channel. Otherwise bilinear-sample with the center mapping
   `fx = (x + 0.5) * sx - 0.5` clamped to the last pixel.
5. Blit: source-over. A fully opaque source pixel replaces the destination. A
   partial one mixes per channel with
   `v = (src * a + dst * da * (1 - a)) / oa` and stores `oa = a + da * (1 - a)`
   as alpha.
6. Fill: let `a = alpha / 255`. When `a >= 1`, overwrite red, green, and blue
   with the fill and set alpha to 255. When `a < 1`, lerp each red, green, and
   blue channel with `fill * a + old * (1 - a)` and set alpha to
   `max(old_alpha, a * 255)`.
7. Stroke: call fill four times for the top, bottom, left, and right edges.
8. Label: `text_width = char_count * 6 * scale`. Draw each set glyph bit as a
   `scale` by `scale` square at
   `(round(x) + c * scale + advance, y + r * scale)`, with an advance of
   `6 * scale` per character. The label box is
   `text_width + 2 * pad` by `7 * scale + 2 * pad`.

## Attribution

Extracted and adapted from Impeccable,
https://github.com/pbakaus/impeccable, Apache-2.0, copyright Paul Bakaus.
Source: `crates/comp/src/raster.rs`, `crates/comp/src/png_io.rs`,
`crates/comp/src/jsnum.rs`, `crates/comp/src/lib.rs`.
