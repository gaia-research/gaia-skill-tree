<style>
.mf .asks{list-style:none;padding:0;margin:0}
.mf .asks li{display:grid;grid-template-columns:1fr 1fr;gap:.1rem 1.6rem;border-top:1px solid var(--m-line);padding:.7rem 0 .75rem}
.mf .ask{grid-row:span 2;font-weight:600}.mf .got{overflow-wrap:anywhere}.mf .was{font-size:.84rem;color:var(--m-mute);overflow-wrap:anywhere}
.mf .got b{display:inline-block;margin-right:.35rem;padding:.02rem .5rem;border-radius:999px;font-size:.78rem;white-space:nowrap;box-shadow:inset 0 0 0 1px var(--m-rule)}
.mf .right .got b{background:var(--m-new);color:#fff;box-shadow:none}.mf .partly .got b{color:var(--m-new);box-shadow:inset 0 0 0 1px var(--m-new)}
#fig-graph .legend .old{background:var(--m-soft);box-shadow:inset 0 0 0 1px var(--m-rule)}
.mf .arrivals+h4{margin-top:1.3rem}
.mf .net{display:block;width:100%;max-width:36rem;height:auto;margin:0 auto}
.mf .net path{fill:none}.mf .net .e{stroke:var(--m-rule);stroke-width:1}.mf .net .h{stroke:var(--m-new);stroke-width:1.5}
.mf .net rect{fill:var(--m-soft);stroke:var(--m-rule)}.mf .net .new rect{fill:var(--m-new);stroke:var(--m-new)}
.mf .net text{font:600 11.5px var(--font-sans);text-anchor:middle;fill:var(--m-ink)}.mf .net .new text{fill:#fff}
.mf .net .t{font-weight:500;fill:var(--m-mute);text-anchor:start}.mf .net .end{text-anchor:end}
#fig-graph.mf .tv td:last-child{white-space:normal;min-width:14rem}
@media(max-width:700px){.mf .asks li{grid-template-columns:1fr}.mf .ask{grid-row:auto}}
</style>
