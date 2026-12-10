// Four small calculations with continuously adjustable inputs. All run offline.
function addDemo(id, title, body, update) {
  const anchor = document.getElementById(id);
  if (!anchor) return;
  const demo = document.createElement('section');
  demo.className = 'mini-lab';
  demo.innerHTML = '<h4>'+title+'</h4>'+body+'<output aria-live="polite"></output>';
  anchor.after(demo);
  const redraw = () => update(demo, demo.querySelector('output'));
  demo.addEventListener('input', redraw);
  demo.addEventListener('click', event => {
    const choice = event.target.closest('button[data-pos]');
    if (choice) {
      demo.querySelectorAll('button[data-pos]').forEach(b => b.setAttribute('aria-pressed', String(b === choice)));
      redraw();
    }
  });
  redraw();
}

addDemo('t05-figure','如果只改最后一个数，谁能看见它？',
  '<p>三个位置的打分都设为零，可见的数平分权重。选一个读取位置，再拖动最后一个数。</p>'+
  '<div class="case-controls">'+[0,1,2].map(i=>'<button type="button" data-pos="'+i+'" aria-pressed="'+(i===2)+'">读位置 '+i+'</button>').join('')+'</div>'+
  '<label>最后一个数 <input type="range" min="2" max="80" value="8" step="1"> <b data-value></b></label><div class="heat-grid" aria-hidden="true"></div>',
  (demo, out) => {
    const value=Number(demo.querySelector('input').value), pos=Number(demo.querySelector('[aria-pressed=true]').dataset.pos);
    const values=[2,5,value];
    demo.querySelector('[data-value]').textContent=value;
    let html='<b>读取位置</b>'+values.map(v=>'<b>值 '+v+'</b>').join('');
    for(let row=0;row<3;row++) {
      html+='<b>位置 '+row+'</b>';
      for(let col=0;col<3;col++) {
        const visible=col<=row;
        html+='<span class="'+(visible?'seen':'future')+(row===pos?' chosen':'')+'">'+(visible?(row===0?'1':'1/'+(row+1)):'遮住')+'</span>';
      }
    }
    demo.querySelector('.heat-grid').innerHTML=html;
    const take=values.slice(0,pos+1);
    out.textContent='位置 '+pos+' 只能读到 ['+take.join(', ')+']。读出为 ('+take.join(' + ')+') ÷ '+take.length+' = '+Number((take.reduce((a,b)=>a+b,0)/take.length).toFixed(3))+'。';
  });

addDemo('t07-figure','两支箭头一起转，点积会变吗？',
  '<p>绿色是查询 Q = (1, 2)，棕色是键 K = (3, −1)。先固定间距、移动两支箭头，再只改它们相隔几格。</p>'+
  '<label>Q 所在位置 <input type="range" data-start min="0" max="15" value="2"> <b data-q></b></label>'+
  '<label>K 比 Q 靠后几格 <input type="range" data-gap min="0" max="7" value="3"> <b data-k></b></label>'+
  '<canvas class="arrow-plot" width="560" height="360" aria-label="旋转后的两支箭头，数值见下方">旋转后的点积见下方文字。</canvas>',
  (demo,out) => {
    const start=Number(demo.querySelector('[data-start]').value),gap=Number(demo.querySelector('[data-gap]').value);
    demo.querySelector('[data-q]').textContent=start;demo.querySelector('[data-k]').textContent=gap;
    const turn=(x,y,t)=>[x*Math.cos(.4*t)-y*Math.sin(.4*t),x*Math.sin(.4*t)+y*Math.cos(.4*t)];
    const q=turn(1,2,start),k=turn(3,-1,start+gap);
    const ctx=demo.querySelector('canvas').getContext('2d'), ox=280,oy=180,s=47;
    ctx.clearRect(0,0,560,360);
    ctx.lineWidth=1;ctx.strokeStyle='#e3e9e2';ctx.beginPath();
    for(let i=-5;i<=5;i++){ctx.moveTo(ox+i*s,10);ctx.lineTo(ox+i*s,350)}
    for(let i=-3;i<=3;i++){ctx.moveTo(10,oy+i*s);ctx.lineTo(550,oy+i*s)}
    ctx.stroke();ctx.strokeStyle='#899a8a';ctx.lineWidth=2;ctx.beginPath();
    ctx.moveTo(10,oy);ctx.lineTo(550,oy);ctx.moveTo(ox,10);ctx.lineTo(ox,350);ctx.stroke();
    function arrow([x,y],label,color) {
      const ex=ox+s*x,ey=oy-s*y,angle=Math.atan2(ey-oy,ex-ox);
      ctx.strokeStyle=color;ctx.fillStyle=color;ctx.lineWidth=4;ctx.beginPath();
      ctx.moveTo(ox,oy);ctx.lineTo(ex,ey);ctx.stroke();ctx.beginPath();ctx.moveTo(ex,ey);
      ctx.lineTo(ex-14*Math.cos(angle-.45),ey-14*Math.sin(angle-.45));
      ctx.lineTo(ex-14*Math.cos(angle+.45),ey-14*Math.sin(angle+.45));ctx.fill();
      ctx.font='bold 19px sans-serif';ctx.fillText(label,ex+7,ey-2);
    }
    arrow(q,'Q','#216c55');arrow(k,'K','#ab572d');
    out.textContent='Q 在 '+start+'，K 在 '+(start+gap)+'，相隔 '+gap+' 格。旋转后的点积为 '+(q[0]*k[0]+q[1]*k[1]).toFixed(5)+'。';
  });

function bars(demo, entries, max) {
  const container=demo.querySelector('.chart-bars');
  container.replaceChildren();
  for(const [name,value,cls] of entries) {
    const row=document.createElement('div');row.className=cls;
    const label=document.createElement('span');label.textContent=name;
    const track=document.createElement('span');track.className='track';
    const bar=document.createElement('span');bar.className='fill';bar.style.setProperty('--amount', (100*Math.abs(value)/max)+'%');
    track.append(bar);
    const number=document.createElement('strong');number.textContent=String(Number(value.toFixed(3)));
    row.append(label,track,number);container.append(row);
  }
}
addDemo('t18-figure','最后一步拿到 1 分，前一步分到多少？',
  '<p>沿用脚本的两步轨迹，奖励是 [0, 1]，价值估计都是零，γ = 1。拖动 λ 看前一步的优势。</p>'+
  '<label>传递系数 λ <input type="range" min="0" max="1" step="0.05" value="0.9"> <b data-value></b></label>'+
  '<div class="chart-bars" aria-hidden="true"></div>',
  (demo,out) => {
    const lam=Number(demo.querySelector('input').value);demo.querySelector('[data-value]').textContent=lam;
    bars(demo,[['第一步',lam,''],['最后一步',1,'']],1);
    out.textContent='从后往前算。最后一步的优势是 1，第一步的优势是 0 + 1 × '+lam+' × 1 = '+lam+'。';
  });
addDemo('t21-figure','亲手圈出哪些位置算作模型动作',
  '<p>勾选的位置会参与本题的平均损失。试着把「工具返回」勾上，再比较四个位置的直接梯度。</p>'+
  '<div class="control">'+['调用的首词','调用的次词','工具返回','最终回答'].map((s,i)=>'<label><input type="checkbox" '+(i!==2?'checked':'')+'> '+s+'</label>').join('')+'</div>'+
  '<div class="chart-bars" aria-hidden="true"></div>',
  (demo,out) => {
    const mask=Array.from(demo.querySelectorAll('input'),c=>Number(c.checked));
    const total=mask.reduce((a,b)=>a+b,0);
    if (!total) {demo.querySelector('.chart-bars').replaceChildren();out.textContent='一个位置也没选，平均损失的分母是零。先选一个模型动作。';return}
    const grad=mask.map(v=>v?-1/total:0);
    bars(demo,grad.map((v,i)=>[['调用首词','调用次词','工具返回','最终回答'][i],v,i===2?'env':'']),1);
    out.textContent='选中 '+total+' 个位置。梯度依次为 ['+grad.map(v=>Number(v.toFixed(3))).join(', ')+']。'+(mask[2]?'工具返回也分到了梯度；训练时应该把这一格去掉。':'工具返回的直接梯度为 0，它仍然留在后续回答能读到的上下文中。');
  });
