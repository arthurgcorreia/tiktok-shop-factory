
function on(v){return !(v===undefined||v===null||v===false||v===''||v==='none'||v==='false'||v===0);}
function stageSetup(tl,I,P,D){var st=P.STAGE||'grid';function el(s){return document.getElementById(I+'-'+s);}
 var g=(st==='grid'),r=(st==='rays');
 el('grid').style.display=g?'block':'none';el('brk').style.display=g?'block':'none';
 el('rays').style.display=r?'block':'none';el('spk').style.display=r?'block':'none';
 if(r){tl.fromTo('#'+I+'-rays',{rotation:0},{rotation:8,duration:D,ease:'none'},0);
  var ks=el('spk').children;for(var k=0;k<ks.length;k++){tl.fromTo(ks[k],{scale:.6,opacity:.55,transformOrigin:'50% 50%'},{scale:1,opacity:1,duration:.8,ease:'sine.inOut',yoyo:true,repeat:Math.max(0,Math.floor(D/.8)-1)},k*.13);}}
 if(g){tl.fromTo('#'+I+'-grid',{y:0},{y:40,duration:D,ease:'none'},0);}
 var ch=el('ch'),sb=el('sub');ch.style.display=on(P.CHAPTER)?'inline-block':'none';sb.style.display=on(P.SUB)?'inline-block':'none';
 if(on(P.CHAPTER)&&!on(P.CONT))tl.fromTo(ch,{scale:.6,opacity:0},{scale:1,opacity:1,duration:.2,ease:'back.out(2)'},0);
 if(on(P.SUB)&&!on(P.CONT))tl.fromTo(sb,{scale:.6,opacity:0},{scale:1,opacity:1,duration:.2,ease:'back.out(2)'},.06);
}
function holdPose(p,img,src,W){if(!on(src)){img.style.display='none';return;}var lg=document.getElementById(p+'-legs'),dx=(lg&&lg.style.display!=='none')?34:0;gsap.set('#'+p+'-armR',{rotation:-22,transformOrigin:'50% 4%'});img.style.width=W+'px';img.style.left=(581+dx-W/2)+'px';img.style.top=(711-W*0.78)+'px';}
function counterTo(tl,el,from,to,t,dur,fmt){var o={v:from};el.textContent=fmt(from);tl.to(o,{v:to,duration:dur,ease:'none',onUpdate:function(){el.textContent=fmt(Math.round(o.v));}},t);}
function glowAt(tl,el,t){tl.fromTo(el,{scale:0,opacity:0},{scale:1,opacity:1,duration:.3,ease:'back.out(1.6)'},t);}
