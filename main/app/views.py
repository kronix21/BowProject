from django.shortcuts import render, get_object_or_404, redirect
from django.views.decorators.http import require_POST
from django.contrib import messages
from .models import Product, Category, Order, OrderItem
from .cart import Cart
from .forms import OrderCreateForm, ReviewForm, RegisterForm, ProductForm, OrderStatusForm
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from .decorators import admin_required
from django.db.models import Q
from django.db.models.deletion import ProtectedError

def home(request):
    new_arrivals = Product.objects.filter(is_new=True)[:3]
    if not new_arrivals:
        new_arrivals = Product.objects.all()[:3]
    collections = Category.objects.all()[:3]
    return render(request, 'home.html', {
        'new_arrivals': new_arrivals,
        'collections': collections,
    })

@login_required
def catalog(request):
    products = Product.objects.prefetch_related('categories').all()
    categories = Category.objects.all().order_by('name')

    selected_categories = request.GET.getlist('category')
    selected_colors = request.GET.getlist('color')
    selected_materials = request.GET.getlist('material')
    selected_attachments = request.GET.getlist('attachment')
    q = request.GET.get('q')
    sort = request.GET.get('sort')

    if selected_categories:
        products = products.filter(categories__slug__in=selected_categories).distinct()

    if selected_colors:
        color_q = Q()
        for c in selected_colors:
            color_q |= Q(color__iexact=c.strip())
        products = products.filter(color_q)

    if selected_materials:
        mat_q = Q()
        for m in selected_materials:
            mat_q |= Q(material__iexact=m.strip())
        products = products.filter(mat_q)

    if selected_attachments:
        products = products.filter(attachment_type__in=selected_attachments)

    if q:
        products = products.filter(
            Q(name__icontains=q) | Q(description__icontains=q)
        )

    if sort == 'price_asc':
        products = products.order_by('price')
    elif sort == 'price_desc':
        products = products.order_by('-price')

    # Убираем дубли с учётом пробелов и регистра
    colors = sorted(
        {c.strip().capitalize() for c in Product.objects.values_list('color', flat=True) if c and c.strip()},
        key=str.lower
    )
    materials = sorted(
        {m.strip().capitalize() for m in Product.objects.values_list('material', flat=True) if m and m.strip()},
        key=str.lower
    )

    context = {
        'products': products.distinct(),
        'categories': categories,
        'colors': colors,
        'materials': materials,
        'attachment_choices': Product.ATTACHMENT_CHOICES,
        'selected_categories': selected_categories,
        'selected_colors': selected_colors,
        'selected_materials': selected_materials,
        'selected_attachments': selected_attachments,
        'search_query': q or '',
    }
    return render(request, 'catalog.html', context)

@login_required
def product_detail(request, slug):
    product = get_object_or_404(Product.objects.prefetch_related('categories'), slug=slug)

    related_products = Product.objects.filter(
        is_active=True,
        categories__in=product.categories.all()
    ).exclude(id=product.id).distinct()[:4]

    # 1. Есть ли у пользователя доставленный заказ с этим товаром?
    has_delivered_order = Order.objects.filter(
        user=request.user,
        status='done',
        items__product=product
    ).exists()

    # 2. Уже оставлял отзыв?
    already_reviewed = product.reviews.filter(user=request.user).exists()

    can_review = has_delivered_order and not already_reviewed

    review_form = ReviewForm()

    if request.method == 'POST' and 'submit_review' in request.POST:
        if not has_delivered_order:
            messages.error(
                request,
                'Оставить отзыв можно только после получения заказа с этим товаром (статус «Доставлен»).'
            )
            return redirect('product_detail', slug=product.slug)

        if already_reviewed:
            messages.error(request, 'Вы уже оставили отзыв на этот товар.')
            return redirect('product_detail', slug=product.slug)

        review_form = ReviewForm(request.POST)
        if review_form.is_valid():
            review = review_form.save(commit=False)
            review.product = product
            review.user = request.user
            review.author = request.user.get_full_name() or request.user.username
            review.save()
            messages.success(request, 'Спасибо! Ваш отзыв опубликован.')
            return redirect('product_detail', slug=product.slug)

    return render(request, 'product_detail.html', {   # путь к вашему шаблону
        'product': product,
        'related_products': related_products,
        'review_form': review_form,
        'has_delivered_order': has_delivered_order,
        'already_reviewed': already_reviewed,
        'can_review': can_review,
    })
@login_required
@require_POST
def cart_add(request, product_id):
    cart = Cart(request)
    product = get_object_or_404(Product, id=product_id)
    quantity = int(request.POST.get('quantity', 1))
    cart.add(product=product, quantity=quantity)
    messages.success(request, f'«{product.name}» добавлен в корзину.')
    if request.POST.get('buy_now'):
        return redirect('cart_detail')
    return redirect(request.META.get('HTTP_REFERER', 'catalog'))

@login_required
@require_POST
def cart_update(request, product_id):
    cart = Cart(request)
    quantity = int(request.POST.get('quantity', 1))
    cart.update(product_id, quantity)
    return redirect('cart_detail')

@login_required
@require_POST
def cart_remove(request, product_id):
    cart = Cart(request)
    cart.remove(product_id)
    return redirect('cart_detail')

@login_required
def cart_detail(request):
    cart = Cart(request)
    return render(request, 'cart.html', {'cart': cart})

@login_required
def checkout(request):
    cart = Cart(request)
    if len(cart) == 0:
        return redirect('catalog')

    if request.method == 'POST':
        form = OrderCreateForm(request.POST)
        if form.is_valid():
            order = form.save(commit=False)
            order.total_price = cart.get_total_price()
            order.user = request.user
            order.save()
            for item in cart:
                OrderItem.objects.create(
                    order=order,
                    product_id=item['product_id'],
                    price=item['price'],
                    quantity=item['quantity']
                )
            request.session['cart'] = {}
            request.session.modified = True
            messages.success(request, f'Заказ №{order.id} успешно оформлен! Мы свяжемся с вами для подтверждения.')
            return redirect('catalog')
    else:
        form = OrderCreateForm()

    return render(request, 'checkout.html', {'cart': cart, 'form': form})

def about(request):
    """Страница «О нас» — доступна всем, включая гостей."""
    return render(request, 'about.html')

def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            messages.success(request, 'Регистрация прошла успешно. Добро пожаловать!')
            return redirect('profile')
    else:
        form = RegisterForm()
    return render(request, 'register.html', {'form': form})

def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            login(request, user)
            messages.success(request, f'Здравствуйте, {user.username}!')
            return redirect(request.GET.get('next') or 'home')
    else:
        form = AuthenticationForm()
    return render(request, 'login.html', {'form': form})

def logout_view(request):
    logout(request)
    messages.info(request, 'Вы вышли из аккаунта.')
    return redirect('home')

@login_required
def profile(request):
    orders = request.user.orders.all().order_by('-created_at')
    return render(request, 'profile.html', {'orders': orders})


# ========== УПРАВЛЕНИЕ КАТАЛОГОМ (только админ) ==========
@admin_required
def manage_products(request):
    products = Product.objects.all().order_by('-created_at')
    return render(request, 'manage_products.html', {'products': products})


@admin_required
def manage_product_create(request):
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, 'Товар успешно добавлен.')
            return redirect('manage_products')
    else:
        form = ProductForm()
    return render(request, 'manage_product_form.html', {
        'form': form,
        'title': 'Добавить товар',
        'is_edit': False,
    })


@admin_required
def manage_product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            form.save()
            messages.success(request, 'Товар обновлён.')
            return redirect('manage_products')
    else:
        form = ProductForm(instance=product)
    return render(request, 'manage_product_form.html', {
        'form': form,
        'title': 'Редактировать товар',
        'is_edit': True,
        'product': product,
    })


@admin_required
def manage_product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        try:
            product.delete()
            messages.success(request, f'Товар «{product.name}» полностью удалён.')
        except ProtectedError:
            product.is_active = False
            product.save(update_fields=['is_active'])
            messages.warning(
                request,
                f'Товар «{product.name}» участвует в заказах, поэтому скрыт из каталога (архивирован).'
            )
        return redirect('manage_products')
    return render(request, 'manage_product_confirm_delete.html', {'product': product})

# ========== УПРАВЛЕНИЕ ЗАКАЗАМИ ==========

@admin_required
def manage_orders(request):
    orders = Order.objects.prefetch_related('items__product').all().order_by('-created_at')

    status = request.GET.get('status')
    q = request.GET.get('q')

    if status:
        orders = orders.filter(status=status)

    if q:
        orders = orders.filter(
            Q(id__icontains=q) |
            Q(full_name__icontains=q) |
            Q(phone__icontains=q) |
            Q(email__icontains=q)
        )

    context = {
        'orders': orders,
        'status_choices': Order.STATUS_CHOICES,
        'selected_status': status or '',
        'search_query': q or '',
        'orders_count': orders.count(),
    }
    return render(request, 'manage_orders.html', context)


@admin_required
def manage_order_detail(request, pk):
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product'),
        pk=pk
    )

    if request.method == 'POST':
        form = OrderStatusForm(request.POST, instance=order)
        if form.is_valid():
            form.save()
            messages.success(request, f'Статус заказа №{order.id} обновлён.')
            return redirect('manage_order_detail', pk=order.id)
    else:
        form = OrderStatusForm(instance=order)

    return render(request, 'manage_order_detail.html', {
        'order': order,
        'form': form,
    })


@admin_required
def manage_order_delete(request, pk):
    order = get_object_or_404(Order, pk=pk)

    if request.method == 'POST':
        order_id = order.id
        order.delete()  # OrderItem удалятся каскадно (on_delete=CASCADE)
        messages.success(request, f'Заказ №{order_id} удалён.')
        return redirect('manage_orders')

    return render(request, 'manage_order_confirm_delete.html', {'order': order})