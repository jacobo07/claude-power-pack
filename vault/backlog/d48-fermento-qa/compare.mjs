// Side-by-side 1:1 crop (original | candidate) on the page's flour background, crust edge + basil + mozzarella.
import sharp from 'sharp';
const [, , a, b, out] = process.argv;
const region = { left: 380, top: 40, width: 560, height: 520 };
const crop = (f) => sharp(f).resize(1400).flatten({ background: '#f0e8db' }).extract(region).png().toBuffer();
const [A, B] = await Promise.all([crop(a), crop(b)]);
await sharp({ create: { width: region.width * 2 + 12, height: region.height, channels: 3, background: '#15110e' } })
  .composite([{ input: A, left: 0, top: 0 }, { input: B, left: region.width + 12, top: 0 }])
  .png().toFile(out);
