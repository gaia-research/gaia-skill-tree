<figure class="mf" id="fig-explain">
<h4>Ask why a skill has its score</h4>
<p class="sub">The same command, before and after.</p>
<div class="terms"><div class="term"><p>gaia-cli 10.0.1</p><pre>$ gaia trust explain fahniazz/captions
<b>ImportError: cannot import name
'load_registry' from 'gaia_cli.registry'</b></pre></div><div class="term"><p>Next release</p><pre>$ gaia trust explain fahniazz/captions
Trust Magnitude: 104.98 (grade: A)

  github-stars-own    68.98
  repo-own            36.00</pre></div></div>
<figcaption>Output shortened. The repair is finished and ships with the next release of the command-line tool.</figcaption>
</figure>
