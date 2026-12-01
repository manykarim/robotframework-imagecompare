// Renders page.html in headless Chromium with rendering-noise variants (n_*)
// and real content changes (r_*). Usage: node render_variants.js <outdir>
const { chromium } = require('playwright');
const path = require('path'); const fs = require('fs');
const out = process.argv[2] || 'out'; fs.mkdirSync(out, {recursive: true});
const page = 'file://' + path.join(__dirname, 'page.html');
const variants = {
  ref: {},
  // rendering noise (should PASS)
  n_hint_full: {args:['--font-render-hinting=full']},
  n_hint_medium: {args:['--font-render-hinting=medium']},
  n_no_subpixel: {args:['--disable-font-subpixel-positioning']},
  n_gpu_raster: {args:['--enable-gpu-rasterization','--force-gpu-rasterization']},
  n_shift_025: {js:"c.style.setProperty('--dx','0.25px')"},
  n_shift_050: {js:"c.style.setProperty('--dx','0.5px')"},
  // real changes (should FAIL)
  r_digit: {js:"document.getElementById('p').textContent='19.98 EUR'"},
  r_order: {js:"document.getElementById('o').textContent='#4717'"},
  r_period: {js:"document.querySelector('p').innerHTML+='.'"},
  r_color_btn: {js:"document.querySelector('button').style.background='#eee'"},
  r_circle_color: {js:"document.querySelector('circle').setAttribute('fill','#36d')"},
  r_border_1px: {js:"document.querySelector('button').style.borderRadius='7px'"},
  r_shift_2px: {js:"c.style.setProperty('--dx','2px')"},
  r_missing_row: {js:"document.querySelectorAll('tr')[2].remove()"},
};
(async () => {
  for (const [name, v] of Object.entries(variants)) {
    const b = await chromium.launch({args: v.args || []});
    const p = await b.newPage({viewport: {width: 800, height: 480}});
    await p.goto(page);
    if (v.js) await p.evaluate("(()=>{const c=document.getElementById('c');" + v.js + "})()");
    await p.screenshot({path: path.join(out, (name === 'ref' ? '' : 'v_') + name + '.png')});
    await b.close();
  }
})();
