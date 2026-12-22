<style>
.mf{--m-ink:#111;--m-mute:#5f5f5f;--m-line:#e3e3df;--m-soft:#f6f6f3;--m-new:#1d4ed8;--m-old:#868c98;--m-rule:#a9aeb8;
  margin:2rem -2rem 2.6rem;padding:1.5rem 1.6rem 1.3rem;background:#fff;border:1px solid var(--m-line);border-radius:6px;
  font-family:var(--font-sans);font-size:.92rem;line-height:1.45;color:var(--m-ink);font-variant-numeric:lining-nums;
  print-color-adjust:exact;-webkit-print-color-adjust:exact}
.mf p,.mf li{text-align:left;hyphens:manual;margin:0}
.mf h3{margin:0 0 .2rem;font:700 1.25rem/1.25 var(--font-sans);text-wrap:balance}
.mf h4{margin:0 0 .7rem;font:700 .95rem/1.3 var(--font-sans)}
.mf .sub{color:var(--m-mute);font-size:.9rem;margin:0 0 1.2rem}
.mf .lead{font-weight:700;font-size:.9rem;margin:0 0 .4rem}
.mf figcaption{color:var(--m-mute);font-size:.84rem;margin-top:1.1rem;text-align:left}
.mf code{background:var(--m-soft)}
.mf a{color:inherit;text-decoration:underline;text-decoration-color:var(--m-rule);text-underline-offset:2px}
.mf a:hover{text-decoration-color:currentColor}
.mf a:focus-visible,.mf summary:focus-visible,.mf .tvs:focus-visible{outline:2px solid var(--m-new);outline-offset:2px}
.mf s,.mf u{text-decoration:none}
.mf .vh{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
.mf .legend{display:flex;flex-wrap:wrap;gap:.3rem 1.1rem;font-size:.84rem;color:var(--m-mute);margin:0 0 .9rem}
.mf .legend s{display:inline-block;width:.75rem;height:.75rem;border-radius:3px;margin-right:.35rem;vertical-align:-1px;background:var(--m-old)}
.mf .legend .new{background:var(--m-new);border-radius:50%}.mf .legend .old{border-radius:50%}
.mf .tv{margin-top:1rem;font-size:.84rem}.mf .tv summary{cursor:pointer;color:var(--m-mute);width:max-content}
.mf .tvs{overflow-x:auto}.mf .tv table{margin:.6rem 0 0;font-family:inherit;font-size:.84rem;min-width:100%}
.mf .tv th,.mf .tv td{padding:.35rem .8rem .35rem 0;font-variant-caps:normal;white-space:nowrap}.mf .more{margin-top:.6rem}
.mf.hero{border:0;padding:0;margin-top:1rem}
.mf.hero h3{font-size:1.7rem}.mf.hero .sub{font-size:1rem;max-width:34rem}
.mf .crown{display:block;width:100%;height:auto;margin:.4rem 0 .5rem}
.mf .crown path{fill:none}.mf .crown .e{stroke:#7d8492;stroke-width:.7;opacity:.3}.mf .crown .h{stroke:var(--m-new);stroke-width:2.4}
.mf .crown circle{fill:var(--m-old);stroke:#fff;stroke-width:1}.mf .crown circle:hover{fill:var(--m-ink)}
.mf .crown .n{fill:var(--m-new);stroke-width:2.5}.mf .crown g text{fill:#fff;font:700 11.5px var(--font-sans);text-anchor:middle;pointer-events:none}.mf .crown .t{fill:var(--m-mute);font:500 12px var(--font-sans)}
.mf .base{display:flex;justify-content:space-between;gap:1rem;font-size:.84rem;color:var(--m-mute);border-top:1px solid var(--m-line);padding-top:.5rem}
.mf .tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:1rem;margin-top:1.4rem}
.mf .tile b{display:block;font-size:2.6rem;line-height:1.05;font-weight:700}
.mf .tile span{display:block;font-size:.95rem}.mf .tile i{display:block;font-style:normal;font-size:.88rem;font-weight:700;color:var(--m-new)}
.mf .arrivals{list-style:none;padding:0;margin:0;display:grid;grid-template-columns:1fr 1fr;gap:0 2rem}
.mf .arrivals li{border-top:1px solid var(--m-line);padding:.75rem 0 .85rem}
.mf .arrivals .who{font-weight:600;margin-bottom:.15rem;overflow-wrap:anywhere}.mf .arrivals .who b{white-space:nowrap}.mf .hid{color:var(--m-mute)}
.mf .tag{display:inline-block;margin-top:.4rem;padding:.05rem .55rem;border-radius:999px;font-style:normal;font-size:.74rem;font-weight:600;white-space:nowrap;color:var(--m-new);box-shadow:inset 0 0 0 1px var(--m-new)}
.mf .tag.gold{color:#7a4a00;box-shadow:inset 0 0 0 1px #c8a84b;background:#fdf8ea}
.mf .caps{display:grid;grid-template-columns:1fr 1fr;gap:1.6rem 1.8rem}
.mf .cap{text-align:center;display:flex;flex-direction:column}
.mf .n{border-radius:6px;padding:.5rem .6rem;font-size:.86rem;overflow-wrap:anywhere}
.mf .skill{border:1.5px solid var(--m-rule)}.mf .skill span{color:var(--m-mute)}
.mf .v{width:1.5px;height:16px;background:var(--m-old);margin:0 auto}
.mf .core{background:var(--m-new);color:#fff;position:relative;padding:.65rem .6rem}
.mf .core i{position:absolute;left:-10px;top:-10px;width:1.6rem;height:1.6rem;line-height:1.6rem;border-radius:50%;background:#fff;color:var(--m-new);box-shadow:0 0 0 2px var(--m-new);font-style:normal;font-weight:700;font-size:.82rem}
.mf .core strong{display:block;font-size:1rem}.mf .core span{font-size:.84rem}
.mf .fork{display:block;width:100%;height:22px}.mf .fork path{fill:none;stroke:var(--m-old);stroke-width:1.5;vector-effect:non-scaling-stroke}
.mf .roots{display:grid;grid-template-columns:1fr 1fr;gap:.5rem}.mf .root{background:var(--m-soft);border:1px solid var(--m-line)}
.mf .solo{text-align:center;font-size:.84rem;color:var(--m-mute);margin-top:.6rem}
.mf .duel{margin-bottom:1.4rem}
.mf .dr,.mf .axis{display:grid;grid-template-columns:17.5rem 1fr;gap:.8rem;align-items:center}
.mf .dl{display:flex;gap:.5rem;align-items:center;font-size:.88rem;line-height:1.35}.mf .dl>div{min-width:0}
.mf .dl span span,.mf .dl div>span{display:block;font-size:.82rem;color:var(--m-mute)}.mf .dl strong{color:var(--m-ink)}.mf .dl b{white-space:nowrap}
.mf .laurel{position:relative;flex:none;width:40px;height:40px}.mf .laurel img{position:absolute;inset:0;width:40px;height:40px;display:block}
.mf .laurel b{position:absolute;inset:8px;border-radius:50%;background:var(--m-new);color:#fff;display:grid;place-items:center;font-size:.85rem}
.mf .duel .dr{padding:.25rem 0}
.mf .dp{position:relative;height:2.9rem;border-left:1px solid var(--m-rule)}
.mf .th{position:absolute;top:0;bottom:0;width:0;border-left:1.5px dashed var(--m-rule)}
.mf .dp u{position:absolute;left:0;top:50%;height:18px;margin-top:-9px;border-radius:0 4px 4px 0;background:var(--m-old)}
.mf .win .dp u{background:var(--m-new)}
.mf .dp em{position:absolute;top:50%;transform:translateY(-50%);display:flex;align-items:center;padding:0 .3rem;margin-left:.2rem;font-style:normal;font-weight:700;font-size:.88rem;background:#fff;white-space:nowrap}
.mf .dp u.ink{background:var(--m-ink);height:16px;margin-top:-8px}.mf .dp u.open{background:#fff;box-shadow:inset 0 0 0 2px var(--m-ink)}
.mf .gr{margin-left:.45rem;width:1.35rem;height:1.35rem;display:grid;place-items:center;border:1.5px solid var(--m-ink);border-radius:4px;font-style:normal;font-size:.78rem}
.mf .rank .dr,.mf .rank .axis{grid-template-columns:19rem 1fr}.mf .rank .dl{align-items:baseline}.mf .rank .dl>i{flex:none;width:1.3rem;font-style:normal;color:var(--m-mute)}
.mf .ax{position:relative;height:1.3rem;font-size:.8rem;color:var(--m-mute)}
.mf .ax span{position:absolute;transform:translateX(-50%);white-space:nowrap}.mf .ax span:first-child{transform:none}
.mf .ax i{font-style:normal}.mf .ax i:before{content:" · "}
.mf .k0{background:#0d9488!important}.mf .k1{background:#c2410c!important}.mf .k2{background:#6d28d9!important}.mf .k3{background:#db2777!important}.mf .k4{background:#4d7c0f!important}
.mf .sc{margin-bottom:1rem}.mf .sc p{margin-bottom:.35rem}.mf .sc p b{margin-left:.4rem}
.mf .seg{display:flex;gap:2px;height:30px}.mf .seg span{border-radius:4px;color:#fff;font-size:.82rem;font-weight:600;line-height:30px;padding-left:.45rem;min-width:0}
.mf .sr{display:grid;grid-template-columns:4.6rem 1fr;gap:.8rem;padding:.6rem 0;border-top:1px solid var(--m-line)}
.mf .sl b{display:block;font-size:1.05rem;line-height:1.2}.mf .sl span{font-size:.84rem;color:var(--m-mute)}
.mf .sl em{font-style:normal;font-weight:700;color:var(--m-new)}
.mf .dots{display:flex;flex-wrap:wrap;align-content:flex-start;align-items:center;gap:3px;padding-top:.25rem}
.mf .dots i{width:10px;height:10px;border-radius:50%;background:var(--m-old)}
.mf .dots i.new{width:14px;height:14px;margin:-2px 0;background:var(--m-new)}.mf .dots i:hover{outline:2px solid var(--m-ink);outline-offset:1px}
.mf .cards{display:grid;grid-template-columns:1fr 1fr;gap:1rem}
.mf .cards section{background:var(--m-soft);border-radius:6px;padding:1rem 1.1rem}.mf .cards .wide{grid-column:1/-1}
.mf .cards section>p{font-size:.84rem;color:var(--m-mute);margin-top:.7rem}
.mf.small{border:0;padding:0}
.mf .ub{display:grid;grid-template-columns:4rem 1fr 2.6rem;gap:.6rem;align-items:center;font-size:.84rem;margin:.3rem 0}
.mf .ub div{height:14px;background:#e4e6ea;border-radius:3px}.mf .ub u{display:block;height:100%;background:var(--m-ink);border-radius:3px;min-width:3px}
.mf .ub b{font-size:1.15rem;text-align:right}
.mf .cal{display:flex;flex-wrap:wrap;gap:.8rem 1.2rem}
.mf .mo p{font-size:.8rem;color:var(--m-mute);margin-bottom:.3rem}.mf .mo div{display:flex;gap:3px}
.mf .mo a{display:grid;place-items:center;width:2.1rem;height:2.1rem;border-radius:4px;background:#fff;box-shadow:inset 0 0 0 1px var(--m-old);text-decoration:none;font-size:.82rem;font-weight:600}
.mf .mo a.new{background:var(--m-new);box-shadow:none;color:#fff}.mf .mo a:hover{box-shadow:0 0 0 2px var(--m-ink)}
.mf .lane{list-style:none;display:grid;grid-template-columns:repeat(4,1fr);padding:0;margin:.9rem 0 0}
.mf .lane li{position:relative;text-align:center;font-size:.86rem;padding:2.5rem .3rem 0}
.mf .lane li:before{content:"";position:absolute;top:1rem;left:-50%;width:100%;height:2px;background:var(--m-ink)}
.mf .lane li:first-child:before{display:none}
.mf .lane em{position:absolute;z-index:1;top:0;left:50%;margin-left:-1rem;width:2rem;height:2rem;line-height:2rem;border-radius:50%;font-style:normal;font-weight:700;background:var(--m-ink);color:#fff}
.mf .gate{list-style:none;padding:0;margin:.6rem 0 0;display:flex;flex-wrap:wrap;gap:.4rem}
.mf .gate li{background:#fff;border:1px solid var(--m-rule);border-radius:6px;padding:.25rem .65rem;font-size:.84rem}
.mf-tip{position:fixed;z-index:50;pointer-events:none;background:#111;color:#fff;font:500 .82rem/1.35 var(--font-sans);padding:.35rem .6rem;border-radius:4px;max-width:18rem;opacity:0}
@media(max-width:700px){
.mf{margin:2rem -.6rem;padding:1.1rem .9rem 1rem}.mf.hero,.mf.small{padding:0}
.mf.hero h3{font-size:1.4rem}.mf .crown circle{r:4.6}.mf .crown .n{r:15}.mf .crown g text{font-size:18px;transform:translateY(2px)}.mf .crown .t{font-size:20px}
.mf .base{font-size:.8rem}.mf .tiles{gap:.5rem}.mf .tile b{font-size:1.9rem}.mf .tile span{font-size:.84rem}.mf .tile i{font-size:.78rem}
.mf .arrivals,.mf .caps,.mf .cards{grid-template-columns:1fr}
.mf .arrivals a,.mf .more a{display:inline-block;padding:.35rem 0}
.mf .dr,.mf .axis,.mf .rank .dr,.mf .rank .axis{grid-template-columns:1fr;gap:.1rem}.mf .axis>div:first-child{display:none}
.mf .dp,.mf .ax{margin-right:4.6rem}.mf .dp{height:2rem}.mf .rank .dl{padding-top:.5rem}
.mf .ax{height:2.4rem;text-align:center}.mf .ax i{display:block}.mf .ax i:before{content:none}
.mf .sr{grid-template-columns:3.6rem 1fr;gap:.4rem}
.mf .mo a{width:2.6rem;height:2.6rem}.mf .lane li{font-size:.8rem}
}
@media(forced-colors:active){.mf{forced-color-adjust:none}}
@media print{.mf{break-inside:avoid;margin-inline:0}.mf .tv,.mf-tip{display:none}h2{break-after:avoid}}
</style>
