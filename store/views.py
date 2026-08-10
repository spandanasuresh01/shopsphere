import uuid
from decimal import Decimal

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .forms import CheckoutForm, ProfileForm, RegisterForm
from .models import Cart, CartItem, Category, Order, OrderItem, Product, Wishlist


def home(request):
    featured = Product.objects.filter(is_active=True, is_featured=True).select_related("category")[:8]
    latest = Product.objects.filter(is_active=True).select_related("category")[:8]
    categories = Category.objects.all()[:8]
    return render(request, "home.html", {"featured": featured, "latest": latest, "categories": categories})


def product_list(request):
    products = Product.objects.filter(is_active=True).select_related("category")
    categories = Category.objects.all()
    q = request.GET.get("q", "").strip()
    category = request.GET.get("category", "")
    sort = request.GET.get("sort", "")

    if q:
        products = products.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if category:
        products = products.filter(category__slug=category)
    if sort == "low":
        products = products.order_by("price")
    elif sort == "high":
        products = products.order_by("-price")
    else:
        products = products.order_by("-created_at")

    return render(request, "products.html", {
        "products": products,
        "categories": categories,
        "query": q,
        "selected_category": category,
        "selected_sort": sort,
    })


def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug, is_active=True)
    related = Product.objects.filter(category=product.category, is_active=True).exclude(pk=product.pk)[:4]
    wished = request.user.is_authenticated and Wishlist.objects.filter(user=request.user, product=product).exists()
    return render(request, "product_detail.html", {"product": product, "related": related, "wished": wished})


def register_view(request):
    if request.user.is_authenticated:
        return redirect("home")
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            Cart.objects.get_or_create(user=user)
            login(request, user)
            messages.success(request, "Account created successfully.")
            return redirect("home")
    else:
        form = RegisterForm()
    return render(request, "registration/register.html", {"form": form})


@login_required
def profile(request):
    if request.method == "POST":
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Profile updated.")
            return redirect("profile")
    else:
        form = ProfileForm(instance=request.user)
    return render(request, "profile.html", {"form": form})


def _get_cart(user):
    cart, _ = Cart.objects.get_or_create(user=user)
    return cart


@login_required
def cart_view(request):
    cart = _get_cart(request.user)
    return render(request, "cart.html", {"cart": cart})


@login_required
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    if product.stock < 1:
        messages.error(request, "This product is out of stock.")
        return redirect("product_detail", slug=product.slug)

    cart = _get_cart(request.user)
    item, created = CartItem.objects.get_or_create(cart=cart, product=product)
    if not created:
        if item.quantity >= product.stock:
            messages.warning(request, "You have reached the available stock.")
            return redirect("cart")
        item.quantity += 1
    item.save()
    messages.success(request, f"{product.name} added to cart.")
    return redirect(request.POST.get("next") or request.GET.get("next") or "cart")


@login_required
def update_cart(request, item_id):
    item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    if request.method == "POST":
        try:
            quantity = int(request.POST.get("quantity", 1))
        except ValueError:
            quantity = 1
        if quantity <= 0:
            item.delete()
        elif quantity <= item.product.stock:
            item.quantity = quantity
            item.save()
        else:
            messages.error(request, f"Only {item.product.stock} units are available.")
    return redirect("cart")


@login_required
def remove_from_cart(request, item_id):
    item = get_object_or_404(CartItem, id=item_id, cart__user=request.user)
    item.delete()
    messages.info(request, "Item removed from cart.")
    return redirect("cart")


@login_required
@transaction.atomic
def checkout(request):
    cart = _get_cart(request.user)
    items = list(cart.items.select_related("product"))
    if not items:
        messages.warning(request, "Your cart is empty.")
        return redirect("product_list")

    for item in items:
        if item.quantity > item.product.stock or not item.product.is_active:
            messages.error(request, f"Stock changed for {item.product.name}. Please update your cart.")
            return redirect("cart")

    total = cart.get_total()

    if request.method == "POST":
        form = CheckoutForm(request.POST)
        if form.is_valid():
            order_id = f"ORD-{uuid.uuid4().hex[:10].upper()}"
            payment_method = form.cleaned_data["payment_method"]
            payment_status = "paid" if payment_method == "cod" else "pending"

            order = Order.objects.create(
                user=request.user,
                order_id=order_id,
                total_amount=total,
                shipping_address=form.cleaned_data["shipping_address"],
                payment_method=payment_method,
                payment_status=payment_status,
                notes=form.cleaned_data["notes"],
            )

            for item in items:
                OrderItem.objects.create(
                    order=order,
                    product=item.product,
                    quantity=item.quantity,
                    price=item.product.get_discount_price(),
                )
                item.product.stock -= item.quantity
                item.product.save(update_fields=["stock"])

            cart.items.all().delete()
            messages.success(request, f"Order {order.order_id} placed successfully.")

            if payment_method == "razorpay" and settings.RAZORPAY_KEY_ID and settings.RAZORPAY_KEY_SECRET:
                return redirect("razorpay_payment", order_id=order.order_id)

            if payment_method == "razorpay":
                messages.warning(request, "Razorpay keys are not configured, so the order remains pending.")
            return redirect("order_detail", order_id=order.order_id)
    else:
        form = CheckoutForm()

    return render(request, "checkout.html", {"form": form, "cart": cart, "total": total})


@login_required
def order_history(request):
    orders = Order.objects.filter(user=request.user)
    return render(request, "orders.html", {"orders": orders})


@login_required
def order_detail(request, order_id):
    order = get_object_or_404(Order, order_id=order_id, user=request.user)
    return render(request, "order_detail.html", {"order": order})


@login_required
def wishlist(request):
    items = Wishlist.objects.filter(user=request.user).select_related("product")
    return render(request, "wishlist.html", {"items": items})


@login_required
def toggle_wishlist(request, product_id):
    product = get_object_or_404(Product, id=product_id, is_active=True)
    item = Wishlist.objects.filter(user=request.user, product=product).first()
    if item:
        item.delete()
        messages.info(request, "Removed from wishlist.")
    else:
        Wishlist.objects.create(user=request.user, product=product)
        messages.success(request, "Added to wishlist.")
    return redirect(request.POST.get("next") or request.META.get("HTTP_REFERER") or "product_list")


@login_required
def razorpay_payment(request, order_id):
    order = get_object_or_404(Order, order_id=order_id, user=request.user)
    if not settings.RAZORPAY_KEY_ID or not settings.RAZORPAY_KEY_SECRET:
        messages.error(request, "Razorpay is not configured.")
        return redirect("order_detail", order_id=order.order_id)

    import razorpay
    client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    payment_order = client.order.create({
        "amount": int(order.total_amount * 100),
        "currency": "INR",
        "receipt": order.order_id,
    })
    return render(request, "razorpay.html", {
        "order": order,
        "razorpay_order_id": payment_order["id"],
        "razorpay_key_id": settings.RAZORPAY_KEY_ID,
    })


@login_required
def verify_razorpay(request, order_id):
    order = get_object_or_404(Order, order_id=order_id, user=request.user)
    if request.method != "POST":
        return redirect("order_detail", order_id=order.order_id)

    import razorpay
    client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
    try:
        client.utility.verify_payment_signature({
            "razorpay_order_id": request.POST.get("razorpay_order_id"),
            "razorpay_payment_id": request.POST.get("razorpay_payment_id"),
            "razorpay_signature": request.POST.get("razorpay_signature"),
        })
        order.payment_status = "paid"
        order.save(update_fields=["payment_status", "updated_at"])
        messages.success(request, "Payment verified successfully.")
    except Exception:
        order.payment_status = "failed"
        order.save(update_fields=["payment_status", "updated_at"])
        messages.error(request, "Payment verification failed.")
    return redirect("order_detail", order_id=order.order_id)
