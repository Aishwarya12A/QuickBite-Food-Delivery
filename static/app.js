let cart = JSON.parse(localStorage.getItem("quickbiteCart") || "[]");
let category = "All items";
function saveCart(){localStorage.setItem("quickbiteCart",JSON.stringify(cart));updateCart();}
function addToCart(id,name,price){let item=cart.find(x=>x.id===id);if(item)item.quantity++;else cart.push({id,name,price,quantity:1});saveCart();alert(name+" added to cart.");}
function updateCart(){let count=cart.reduce((n,x)=>n+x.quantity,0);let el=document.getElementById("cartCount");if(el)el.textContent=count;}
function setCategory(value,btn){category=value;document.querySelectorAll(".chip").forEach(x=>x.classList.remove("active"));btn.classList.add("active");filterFoods();}
function filterFoods(){let q=(document.getElementById("search")?.value||"").toLowerCase();document.querySelectorAll(".food-card").forEach(card=>{let okCat=category==="All items"||card.dataset.category.toLowerCase()===category.toLowerCase();card.style.display=okCat&&card.dataset.name.includes(q)?"":"none";});}
function openCart(){document.getElementById("cartModal").classList.remove("hidden");renderCart();}
function closeCart(){document.getElementById("cartModal").classList.add("hidden");}
function renderCart(){let lines=document.getElementById("cartLines");if(!lines)return;let total=0;lines.innerHTML="";if(!cart.length)lines.innerHTML="<p>Your cart is empty.</p>";cart.forEach(x=>{total+=x.price*x.quantity;let row=document.createElement("div");row.className="cart-line";row.innerHTML=`<div><b>${escapeHtml(x.name)}</b><small>₹${x.price} each</small></div><div><button onclick="changeQty(${x.id},-1)">−</button> ${x.quantity} <button onclick="changeQty(${x.id},1)">＋</button> <button onclick="removeItem(${x.id})">Remove</button></div>`;lines.appendChild(row);});document.getElementById("cartTotal").textContent="Total: ₹"+total.toFixed(2);}
function escapeHtml(s){return s.replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
function changeQty(id,delta){let x=cart.find(i=>i.id===id);if(x){x.quantity+=delta;if(x.quantity<=0)cart=cart.filter(i=>i.id!==id);saveCart();renderCart();}}
function removeItem(id){cart=cart.filter(i=>i.id!==id);saveCart();renderCart();}
async function placeOrder(){if(!cart.length){alert("Your cart is empty.");return;}let phone=document.getElementById("phone").value.trim(),address=document.getElementById("address").value.trim();if(!phone||!address){alert("Enter your phone number and delivery address.");return;}let res=await fetch("/checkout",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({items:cart,phone,address})});let data=await res.json();if(!res.ok){alert(data.message||"Could not place order.");return;}cart=[];saveCart();closeCart();alert("Order #"+data.order_id+" placed successfully! Total ₹"+data.total+". Track it in My orders.");window.location.href="/my-orders";}
document.addEventListener("DOMContentLoaded",updateCart);
