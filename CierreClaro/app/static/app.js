const $ = (s) => document.querySelector(s);
const money = (v) => new Intl.NumberFormat('es-CO',{style:'currency',currency:'COP',maximumFractionDigits:0}).format(v || 0);
let products = [], cart = [];
function toast(msg){const el=$('#toast');el.textContent=msg;el.style.display='block';clearTimeout(toast.timer);toast.timer=setTimeout(()=>el.style.display='none',2800)}
async function api(url,options={}){const r=await fetch(url,{headers:{'Content-Type':'application/json'},...options});const d=await r.json();if(!r.ok)throw new Error(d.detail||'No se pudo completar la operación');return d}
function esc(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
async function refresh(){
 products=await api('/api/products');
 $('#products').innerHTML=products.length?'<table class="table"><tr><th>Producto</th><th>Precio</th><th>Stock</th></tr>'+products.map(p=>'<tr><td>'+esc(p.name)+'</td><td>'+money(p.price_cop)+'</td><td>'+p.stock+(p.low_stock?' · Reponer':'')+'</td></tr>').join('')+'</table>':'Aún no hay productos.';
 $('#productSelect').innerHTML='<option value="">Selecciona producto</option>'+products.map(p=>'<option value="'+p.id+'">'+esc(p.name)+' · '+money(p.price_cop)+' · stock '+p.stock+'</option>').join('');
 const d=await api('/api/dashboard');$('#sales').textContent=money(d.gross_sales_cop);$('#received').textContent=money(d.cash_received_cop+d.digital_received_cop);$('#expenses').textContent=money(d.expenses_cop);$('#result').textContent=money(d.estimated_result_cop);
 const rec=await api('/api/receivables');$('#receivables').innerHTML=rec.length?rec.map(x=>'<p>Venta #'+x.sale_id+' · Pendiente: <b>'+money(x.balance_cop)+'</b><br><small>'+esc(x.items)+'</small></p>').join(''):'Sin cuentas pendientes.';
}
function renderCart(){$('#cart').innerHTML=cart.length?cart.map((x,i)=>'<div class="cart-line"><span>'+esc(x.name)+' × '+x.quantity+'</span><span>'+money(x.price_cop*x.quantity)+' <button type="button" data-remove="'+i+'">×</button></span></div>').join(''):'No has agregado productos.';$('#total').textContent=money(cart.reduce((a,x)=>a+x.price_cop*x.quantity,0))}
document.addEventListener('DOMContentLoaded',()=>{
 $('#today').textContent=new Intl.DateTimeFormat('es-CO',{dateStyle:'full'}).format(new Date());
 $('#productForm').addEventListener('submit',async e=>{e.preventDefault();const f=new FormData(e.target),p=Object.fromEntries(f);for(const k of ['cost_cop','price_cop','stock','min_stock'])p[k]=Number(p[k]);try{await api('/api/products',{method:'POST',body:JSON.stringify(p)});e.target.reset();e.target.elements.category.value='General';e.target.elements.min_stock.value=3;await refresh();toast('Producto guardado')}catch(err){toast(err.message)}});
 $('#addItem').addEventListener('click',()=>{const p=products.find(x=>x.id===Number($('#productSelect').value)),q=Number($('#quantity').value);if(!p||!Number.isInteger(q)||q<1)return toast('Selecciona un producto y cantidad válida');const old=cart.find(x=>x.product_id===p.id),qty=(old?.quantity||0)+q;if(qty>p.stock)return toast('No hay existencias suficientes');if(old)old.quantity=qty;else cart.push({product_id:p.id,name:p.name,price_cop:p.price_cop,quantity:q});renderCart()});
 $('#cart').addEventListener('click',e=>{const b=e.target.closest('[data-remove]');if(b){cart.splice(Number(b.dataset.remove),1);renderCart()}});
 $('#saleForm').addEventListener('submit',async e=>{e.preventDefault();if(!cart.length)return toast('Agrega productos a la venta');try{await api('/api/sales',{method:'POST',body:JSON.stringify({payment_method:$('#method').value,items:cart.map(x=>({product_id:x.product_id,quantity:x.quantity}))})});cart=[];renderCart();await refresh();toast('Venta guardada')}catch(err){toast(err.message)}});
 $('#expenseForm').addEventListener('submit',async e=>{e.preventDefault();const p=Object.fromEntries(new FormData(e.target));p.amount_cop=Number(p.amount_cop);try{await api('/api/expenses',{method:'POST',body:JSON.stringify(p)});e.target.reset();e.target.elements.category.value='General';await refresh();toast('Gasto guardado')}catch(err){toast(err.message)}});
 refresh().catch(err=>toast(err.message));
});