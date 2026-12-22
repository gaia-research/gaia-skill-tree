<script>
(function(){
  var tip=document.createElement('div');tip.className='mf-tip';tip.setAttribute('aria-hidden','true');document.body.appendChild(tip);
  function hide(){tip.style.opacity='0';}
  function show(mark,x,y){
    tip.textContent=mark.getAttribute('data-t');tip.style.opacity='1';
    var w=tip.offsetWidth,h=tip.offsetHeight;
    tip.style.left=Math.max(8,Math.min(window.innerWidth-w-8,x-w/2))+'px';
    tip.style.top=(y-h-16<8?y+20:y-h-16)+'px';
  }
  function nearest(fig,x,y){
    var best=null,far=20;
    fig.querySelectorAll('[data-t]').forEach(function(m){
      var r=m.getBoundingClientRect(),d=Math.hypot(r.left+r.width/2-x,r.top+r.height/2-y);
      if(d<far){far=d;best=m;}
    });
    return best;
  }
  document.querySelectorAll('.mf').forEach(function(fig){
    if(!fig.querySelector('[data-t]'))return;
    var sub=fig.querySelector('[data-hint]');
    if(sub)sub.append(sub.getAttribute('data-hint'));
    fig.addEventListener('pointermove',function(e){
      if(e.pointerType==='touch')return;
      var mark=e.target.closest('[data-t]');
      if(mark)show(mark,e.clientX,e.clientY);else hide();
    });
    fig.addEventListener('pointerdown',function(e){
      var mark=e.target.closest('[data-t]')||nearest(fig,e.clientX,e.clientY);
      if(mark)show(mark,e.clientX,e.clientY);else hide();
    });
    fig.addEventListener('pointerleave',function(e){if(e.pointerType!=='touch')hide();});
  });
  window.addEventListener('scroll',hide,{passive:true});
  document.addEventListener('keydown',function(e){if(e.key==='Escape')hide();});
})();
</script>
