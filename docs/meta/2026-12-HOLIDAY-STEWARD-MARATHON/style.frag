<style>
.mf{--m-ink:#111;--m-mute:#666;--m-line:#e3e3df;--m-soft:#f6f6f3;--m-new:#1d4ed8;--m-old:#a9aeb8;--m-gold:#b45309;--m-good:#15803d;
  margin:2.2rem -2rem 2.6rem;padding:1.4rem 1.6rem 1.2rem;background:#fff;border:1px solid var(--m-line);border-radius:6px;
  font-family:var(--font-sans);font-size:.9rem;line-height:1.45;color:var(--m-ink);font-variant-numeric:lining-nums}
.mf p,.mf li{text-align:left;hyphens:manual;margin:0}
.mf h4{margin:0 0 .15rem;font-size:1.08rem;font-weight:700}
.mf .sub{color:var(--m-mute);font-size:.85rem;margin:0 0 1.1rem}
.mf .lead{font-weight:700;font-size:.85rem;margin:0 0 .45rem}
.mf figcaption{color:var(--m-mute);font-size:.8rem;border-top:1px solid var(--m-line);margin-top:1.1rem;padding-top:.7rem;text-align:left}
.mf a{color:inherit;text-decoration:underline;text-decoration-color:var(--m-old);text-underline-offset:2px}
.mf a:hover{text-decoration-color:currentColor}
.mf a:focus-visible,.mf summary:focus-visible{outline:2px solid var(--m-new);outline-offset:2px}
.mf s{text-decoration:none}
.mf .legend{display:flex;flex-wrap:wrap;gap:.3rem 1.1rem;font-size:.8rem;color:var(--m-mute);margin:0 0 .9rem}
.mf .legend s{display:inline-block;width:.7rem;height:.7rem;border-radius:2px;margin-right:.35rem;vertical-align:-1px;background:var(--m-old)}
.mf .legend .new{background:var(--m-new)}.mf .legend .ink{background:var(--m-ink)}.mf .legend .dot{border-radius:50%}
.mf .tiles{display:grid;grid-template-columns:repeat(3,1fr);gap:.7rem;margin-bottom:1.3rem}
.mf .tiles.two{grid-template-columns:repeat(2,1fr)}
.mf .tile{background:var(--m-soft);border-radius:6px;padding:.8rem .9rem}
.mf .tile b{display:block;font-size:2rem;line-height:1.1;font-weight:700}
.mf .tile i{display:block;font-style:normal;font-size:.78rem;font-weight:600;margin-top:.15rem}
.mf .tile span{display:block;font-size:.8rem;color:var(--m-mute)}
.mf .sr{display:grid;grid-template-columns:4.6rem 1fr;gap:.8rem;padding:.55rem 0;border-top:1px solid var(--m-line)}
.mf .sl b{display:block;font-size:1.05rem;line-height:1.2}.mf .sl span{font-size:.8rem;color:var(--m-mute)}
.mf .sl em{font-style:normal;font-weight:700;color:var(--m-ink)}
.mf .dots{display:flex;flex-wrap:wrap;align-content:flex-start;gap:3px;padding-top:.25rem}
.mf .dots i{width:10px;height:10px;border-radius:50%;background:var(--m-old)}
.mf .dots i.new{background:var(--m-new)}.mf .dots i:hover{outline:2px solid var(--m-ink);outline-offset:1px}
.mf .stars+.lead{margin-top:1.1rem}
.mf .chips{list-style:none;padding:0;display:flex;flex-wrap:wrap;gap:.4rem;margin:0}
.mf .chips li{border:1px solid var(--m-line);border-radius:999px;padding:.2rem .7rem;font-size:.82rem;margin:0}
.mf .chips b{margin-left:.4rem}.mf .chips .hid{color:var(--m-mute);border-style:dashed}
.mf .tv{margin-top:1rem;font-size:.82rem}.mf .tv summary{cursor:pointer;color:var(--m-mute);width:max-content}
.mf .tvs{overflow-x:auto}.mf .tv table{margin:.6rem 0 0;font-family:inherit;font-size:.82rem;min-width:100%}
.mf .tv th,.mf .tv td{padding:.35rem .6rem .35rem 0;font-variant-caps:normal;white-space:nowrap}
.mf .duel{margin-bottom:1.3rem}
.mf .dr,.mf .axis{display:grid;grid-template-columns:15.5rem 1fr;gap:.8rem;align-items:center}
.mf .dr{padding:.3rem 0}
.mf .dl{font-size:.85rem;overflow-wrap:anywhere}.mf .dl span{display:block;font-size:.78rem;color:var(--m-mute)}
.mf .dl strong{color:var(--m-ink)}.mf .wreath{vertical-align:-9px;margin:0 .35rem 0 -2px;width:30px;height:30px}
.mf .dp{position:relative;height:2.6rem;border-left:1px solid var(--m-line)}
.mf .dp.slim{height:1.9rem}
.mf .th{position:absolute;top:0;bottom:0;width:0;border-left:1.5px dashed var(--m-mute);opacity:.55}
.mf .rank .dr{padding:0}.mf .rank .dl i{display:inline-block;width:1.5rem;font-style:normal;color:var(--m-mute)}
.mf .dp u.ink{background:var(--m-ink);height:13px;margin-top:-6.5px}
.mf .top{font-size:.82rem;margin-top:.3rem}
.mf .dp u{position:absolute;left:0;top:50%;height:16px;margin-top:-8px;border-radius:0 4px 4px 0;background:var(--m-old)}
.mf .win .dp u{background:var(--m-new)}
.mf .dp em{position:absolute;top:50%;transform:translateY(-50%);padding:0 .35rem;margin-left:.2rem;font-style:normal;font-weight:700;font-size:.85rem;background:#fff}
.mf .ax{position:relative;height:1.2rem;font-size:.75rem;color:var(--m-mute)}
.mf .ax span{position:absolute;transform:translateX(-50%);white-space:nowrap}.mf .axis:not(.ar) .ax span:first-child{transform:none}
.mf .caps{display:grid;grid-template-columns:1fr 1fr;gap:1.4rem 1.6rem}
.mf .cap{text-align:center;display:flex;flex-direction:column}
.mf .n{border-radius:6px;padding:.45rem .6rem;font-size:.82rem;overflow-wrap:anywhere}
.mf .skill{border:1.5px solid var(--m-new)}.mf .skill span{color:var(--m-mute)}
.mf .v{width:1.5px;height:16px;background:var(--m-mute);margin:0 auto}
.mf .core{background:var(--m-ink);color:#fff}.mf .core strong{display:block;font-size:.95rem}.mf .core span{color:#d6d6d2;font-size:.8rem}
.mf .fork{display:block;width:100%;height:22px}.mf .fork path{fill:none;stroke:var(--m-mute);stroke-width:1.5;vector-effect:non-scaling-stroke}
.mf .roots{display:grid;grid-template-columns:1fr 1fr;gap:.5rem}.mf .root{background:var(--m-soft);border:1px solid var(--m-line)}
.mf .solo{text-align:center;font-size:.8rem;color:var(--m-mute);margin-top:.6rem}
.mf .lane{padding:.2rem 0 1.2rem}
.mf .lane ol{list-style:none;display:grid;grid-template-columns:repeat(4,1fr);padding:0;margin:0}
.mf .lane li{position:relative;text-align:center;font-size:.82rem;padding:2.5rem .3rem 0;margin:0}
.mf .lane li:before{content:"";position:absolute;top:1rem;left:-50%;width:100%;height:2px;background:var(--m-ink)}
.mf .lane li:first-child:before{display:none}
.mf .lane em{position:absolute;z-index:1;top:0;left:50%;margin-left:-1rem;width:2rem;height:2rem;line-height:2rem;border-radius:50%;font-style:normal;font-weight:700;background:var(--m-ink);color:#fff}
.mf .lane .wait em{background:#fff;color:var(--m-gold);box-shadow:inset 0 0 0 2px var(--m-gold)}
.mf .lane .off em{background:#fff;box-shadow:inset 0 0 0 2px var(--m-old)}.mf .lane .off{color:var(--m-mute)}
.mf .lane .off:before{background:repeating-linear-gradient(90deg,var(--m-old) 0 6px,transparent 6px 11px)}
.mf .now li:last-child em{background:var(--m-good)}
.mf .ln{font-size:.82rem;color:var(--m-mute);margin-top:.7rem}
.mf .then{border-bottom:1px solid var(--m-line);margin-bottom:1.1rem}
.mf .gate{background:var(--m-soft);border-radius:6px;padding:.8rem .9rem}
.mf .gate ul{list-style:none;padding:0;margin:0;display:flex;flex-wrap:wrap;gap:.4rem}
.mf .gate li{background:#fff;border:1px solid var(--m-line);border-radius:6px;padding:.25rem .65rem;font-size:.82rem;margin:0}
.mf .ar{display:grid;grid-template-columns:14rem 1fr 4.4rem;gap:.8rem;align-items:center}
.mf .al{font-size:.84rem}.mf .al sup{font-size:.7em;margin-left:.15rem}.mf .av{font-size:.82rem;text-align:right;font-variant-numeric:tabular-nums lining-nums;white-space:nowrap}
.mf .ap{position:relative;height:1.75rem;background:repeating-linear-gradient(90deg,var(--m-line) 0 1px,transparent 1px 33.333%)}
.mf .ap:hover{background-color:var(--m-soft)}
.mf .ap u{position:absolute;top:50%;height:2px;margin-top:-1px;background:var(--m-old)}
.mf .ap s{position:absolute;top:50%;width:11px;height:11px;margin:-5.5px 0 0 -5.5px;border-radius:50%;background:var(--m-old);box-shadow:0 0 0 2px #fff}
.mf .ap .ink{background:var(--m-ink)}
.mf .wfs{display:grid;grid-template-columns:1fr 1fr;gap:2rem}
.mf .cells{display:grid;grid-template-columns:repeat(14,1fr);gap:3px}
.mf .cells i{aspect-ratio:1;border-radius:2px;background:var(--m-old)}.mf .cells i.on{background:var(--m-ink)}
.mf .wn{margin-top:.6rem;font-size:.85rem;color:var(--m-mute)}.mf .wn b{font-size:1.5rem;color:var(--m-ink)}
.mf .cal{display:flex;flex-wrap:wrap;gap:1rem 1.3rem}
.mf .mo p{font-size:.78rem;color:var(--m-mute);margin-bottom:.35rem}.mf .mo div{display:flex;gap:3px}
.mf .mo a{display:grid;place-items:center;width:2rem;height:2rem;border-radius:4px;background:#e4e6ea;color:var(--m-ink);text-decoration:none;font-size:.8rem;font-weight:600}
.mf .mo a.new{background:var(--m-new);color:#fff}.mf .mo a:hover{box-shadow:0 0 0 2px var(--m-ink)}
#fig-weeks .legend .old{background:#e4e6ea}
.mf .terms{display:grid;grid-template-columns:1fr 1fr;gap:.8rem}
.mf .term p{font-size:.8rem;color:var(--m-mute);margin-bottom:.35rem}
.mf .term pre{margin:0;height:calc(100% - 1.6rem);background:var(--m-ink);color:#f1f1ee;border:0;border-radius:6px;padding:.9rem 1rem;font-family:var(--font-mono);font-size:.68rem;line-height:1.65;white-space:pre-wrap;overflow-wrap:anywhere}
.mf .term pre b{color:#fca5a5;font-weight:500}
.mf-tip{position:fixed;z-index:50;pointer-events:none;background:#111;color:#fff;font:500 .78rem/1.35 var(--font-sans);padding:.35rem .6rem;border-radius:4px;max-width:18rem;opacity:0}
@media(max-width:700px){
.mf{margin:2rem -.6rem;padding:1.1rem .9rem 1rem}
.mf .tiles{gap:.4rem}.mf .tile{padding:.6rem}.mf .tile b{font-size:1.5rem}.mf .tile i{font-size:.72rem}
.mf .sr{grid-template-columns:3.6rem 1fr;gap:.4rem}
.mf .dp{margin-right:3.2rem}.mf .dl{padding-top:.35rem}.mf .axis:not(.ar) .ax{margin-right:3.2rem}
.mf .dr,.mf .axis:not(.ar){grid-template-columns:1fr;gap:.1rem}.mf .axis:not(.ar)>div:first-child{display:none}
.mf .caps,.mf .wfs,.mf .terms{grid-template-columns:1fr}.mf .terms .term pre{height:auto}
.mf .lane li{font-size:.75rem}
.mf .ar{grid-template-columns:1fr 4rem;gap:0 .6rem;padding:.25rem 0}.mf .al{grid-column:1}.mf .av{grid-column:2;grid-row:1}.mf .ap{grid-column:1/3;margin:0 6px}
.mf .ar.axis .ax{grid-column:1/3;margin:0 6px}.mf .ar.axis>div:not(.ax){display:none}
}
@media print{.mf{break-inside:avoid}}
</style>
