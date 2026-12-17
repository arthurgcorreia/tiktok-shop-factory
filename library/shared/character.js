
function shade(hex,f){hex=String(hex).replace('#','');if(hex.length===3)hex=hex.split('').map(function(c){return c+c}).join('');var n=parseInt(hex,16),r=(n>>16)&255,g=(n>>8)&255,b=n&255;
 function m(c){return Math.max(0,Math.min(255,Math.round(f>0?c+(255-c)*f:c*(1+f))))}return 'rgb('+m(r)+','+m(g)+','+m(b)+')';}
var EXPR={neutral:{b:'neutral',m:'neutral'},worried:{b:'worried',m:'frown'},angry:{b:'angry',m:'frown'},happy:{b:'happy',m:'smile'},proud:{b:'happy',m:'grin'},shocked:{b:'shocked',m:'o',wide:1}};
function on(v){return !(v===undefined||v===null||v===false||v===''||v==='none'||v==='false'||v===0);}
function q(p,s){return document.querySelectorAll('#'+p+' '+s);}
function setupChar(p,c){var sk=c.skin||'#f2b48c',hr=c.hair||'none',cp=c.cap||'none',sh=c.shirt||'#ff7a3d';
 document.getElementById(p+'-s1').setAttribute('stop-color',shade(sk,.35));document.getElementById(p+'-s2').setAttribute('stop-color',shade(sk,-.08));
 document.getElementById(p+'-t1').setAttribute('stop-color',shade(sh,.15));document.getElementById(p+'-t2').setAttribute('stop-color',shade(sh,-.18));
 q(p,'.'+p+'-skinf').forEach(function(e){e.setAttribute('fill',shade(sk,.05))});q(p,'.'+p+'-skind').forEach(function(e){e.setAttribute('fill',shade(sk,-.14))});
 var hairc=on(hr)?hr:(c.mustacheColor||'#6d5a4e');
 document.getElementById(p+'-hair').style.opacity=on(hr)&&!on(cp)?1:0;
 q(p,'.'+p+'-hairf').forEach(function(e){e.setAttribute('fill',on(c.mustacheColor)?c.mustacheColor:hairc)});
 q(p,'.'+p+'-brow').forEach(function(e){e.setAttribute('stroke',shade(on(hr)?hr:'#5b4a40',-.2))});
 q(p,'.'+p+'-capf').forEach(function(e){e.setAttribute('fill',on(cp)?cp:'none')});q(p,'.'+p+'-capd').forEach(function(e){e.setAttribute('fill',on(cp)?shade(cp,-.22):'none')});
 document.getElementById(p+'-cap').style.opacity=on(cp)?1:0;
 document.getElementById(p+'-glasses').style.opacity=on(c.glasses)?1:0;
 document.getElementById(p+'-mustache').style.opacity=on(c.mustache)?1:0;
 var lg=document.getElementById(p+'-legs');if(lg)lg.style.display=c.legs?'inline':'none';
 var bw=document.getElementById(p+'-build');if(bw){var wide=c.build==='wide';bw.setAttribute('transform',wide?'translate(300 0) scale(1.34 1) translate(-300 0)':'');
  var ao=wide?58:(c.legs?34:0);document.getElementById(p+'-armLw').setAttribute('transform',ao?'translate(-'+ao+' '+(wide?6:0)+')':'');document.getElementById(p+'-armRw').setAttribute('transform',ao?'translate('+ao+' '+(wide?6:0)+')':'');}
}
function exprSet(tl,p,name,t,talkMouth){var e=EXPR[name]||EXPR.neutral;
 q(p,'.'+p+'-brow').forEach(function(g){tl.set(g,{opacity:g.getAttribute('data-e')===e.b?1:0},t)});
 var mm=talkMouth||e.m;q(p,'.'+p+'-mouth').forEach(function(g){tl.set(g,{opacity:g.getAttribute('data-m')===mm?1:0},t)});
 tl.set('#'+p+'-eyes',{scale:e.wide?1.22:1,transformOrigin:'50% 50%'},t);}
function mouthSet(tl,p,mm,t){q(p,'.'+p+'-mouth').forEach(function(g){tl.set(g,{opacity:g.getAttribute('data-m')===mm?1:0},t)});}
function exprAt(c,t){return (on(c.expr2)&&t>=(+c.t_expr2||0))?c.expr2:(c.expr||'neutral');}
function animChar(tl,p,c,D,talk){
 exprSet(tl,p,c.expr||'neutral',0);
 if(on(c.expr2)){exprSet(tl,p,c.expr2,+c.t_expr2||0);tl.fromTo('#'+p+'-head',{scale:1},{scale:1.07,duration:.12,yoyo:true,repeat:1,ease:'power2.out',transformOrigin:'50% 80%'},+c.t_expr2||0);}
 tl.to('#'+p+'-head',{rotation:2.5,duration:.9,ease:'sine.inOut',yoyo:true,repeat:Math.max(0,Math.floor((D-.6)/.9)-1),transformOrigin:'50% 90%'},.6);
 tl.to('#'+p+'-body',{scaleY:1.015,duration:1.1,ease:'sine.inOut',yoyo:true,repeat:Math.max(0,Math.floor(D/1.1)-1),transformOrigin:'50% 100%'},0);
 for(var b=1.7;b<D-.3;b+=2.9){tl.to('#'+p+'-eyes',{scaleY:.12,duration:.06,yoyo:true,repeat:1,transformOrigin:'50% 50%'},b);}
 if(c.pose==='up'){tl.fromTo('#'+p+'-armR',{rotation:0},{rotation:-150,duration:.35,ease:'back.out(1.8)',transformOrigin:'50% 4%'},+c.t_pose||.4);}
 if(c.pose==='wave'){tl.fromTo('#'+p+'-armR',{rotation:0},{rotation:-130,duration:.3,ease:'back.out(1.8)',transformOrigin:'50% 4%'},+c.t_pose||.4);tl.to('#'+p+'-armR',{rotation:-110,duration:.25,yoyo:true,repeat:5,ease:'sine.inOut',transformOrigin:'50% 4%'},(+c.t_pose||.4)+.3);}
 if(c.pose==='flex'){var tf=+c.t_pose||.4;tl.fromTo('#'+p+'-armR',{rotation:0},{rotation:-145,duration:.35,ease:'back.out(1.8)',transformOrigin:'50% 4%'},tf);tl.fromTo('#'+p+'-armL',{rotation:0},{rotation:145,duration:.35,ease:'back.out(1.8)',transformOrigin:'50% 4%'},tf);}
 if(talk&&talk.length){var seq=['small','big','small','neutral'];
  talk.forEach(function(iv){var k=0;for(var t=iv[0];t<iv[1]-.04;t+=.11,k++){mouthSet(tl,p,seq[k%4],t);} var ee=EXPR[exprAt(c,iv[1])]||EXPR.neutral; mouthSet(tl,p,ee.m,iv[1]);});}
}
