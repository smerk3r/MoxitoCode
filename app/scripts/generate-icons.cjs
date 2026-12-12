const fs = require('node:fs');
const path = require('node:path');
const sharp = require('sharp');
const source = path.join(__dirname, '../src/assets/moxito-avatar.svg');
const root = path.join(__dirname, '../android/app/src/main/res');
const sizes = { 'mipmap-mdpi':48, 'mipmap-hdpi':72, 'mipmap-xhdpi':96, 'mipmap-xxhdpi':144, 'mipmap-xxxhdpi':192 };
(async () => {
  for (const [folder, size] of Object.entries(sizes)) {
    const dir = path.join(root, folder);
    fs.mkdirSync(dir, { recursive: true });
    const png = await sharp(source).resize(size, size).png().toBuffer();
    await fs.promises.writeFile(path.join(dir, 'ic_launcher.png'), png);
    await fs.promises.writeFile(path.join(dir, 'ic_launcher_round.png'), png);
  }
  console.log('Moxito avatar launcher icons generated.');
})().catch(error => { console.error(error); process.exit(1); });
