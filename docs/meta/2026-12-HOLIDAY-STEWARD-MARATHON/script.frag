<script>
(function(){
  var tip=document.createElement('div');tip.className='mf-tip';tip.setAttribute('aria-hidden','true');document.body.appendChild(tip);
  function hide(){tip.style.opacity='0';}
  document.querySelectorAll('.mf').forEach(function(fig){
    fig.addEventListener('pointermove',function(e){
      var mark=e.target.closest('[data-t]');
      if(!mark){hide();return;}
      tip.textContent=mark.getAttribute('data-t');tip.style.opacity='1';
      var w=tip.offsetWidth,h=tip.offsetHeight;
      tip.style.left=Math.max(8,Math.min(window.innerWidth-w-8,e.clientX-w/2))+'px';
      tip.style.top=(e.clientY-h-14<8?e.clientY+18:e.clientY-h-14)+'px';
    });
    fig.addEventListener('pointerleave',hide);
  });
  window.addEventListener('scroll',hide,{passive:true});
})();
</script>
