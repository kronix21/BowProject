from django.db import models
from django.urls import reverse
from django.contrib.auth.models import User
from django.db.models.signals import post_save
from django.dispatch import receiver


class Category(models.Model):
    name = models.CharField('Название', max_length=100)
    slug = models.SlugField('Слаг', unique=True)
    description = models.TextField('Описание', blank=True)

    class Meta:
        verbose_name = 'Категория'
        verbose_name_plural = 'Категории'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('catalog') + f'?category={self.slug}'


class Product(models.Model):
    ATTACHMENT_CHOICES = [
        ('elastic', 'Резинка'),
        ('clip', 'Зажим'),
        ('hairpin', 'Заколка'),
        ('headband', 'Ободок'),
    ]
    PACKAGE_CHOICES = [
        ('single', 'Один бант'),
        ('pair', 'Пара'),
        ('set', 'Набор'),
    ]

    name = models.CharField('Наименование', max_length=200)
    slug = models.SlugField('Слаг', unique=True)

    # БЫЛО: category = models.ForeignKey(Category, ...)
    # СТАЛО:
    categories = models.ManyToManyField(
        Category,
        related_name='products',
        verbose_name='Категории',
    )

    description = models.TextField('Описание')
    color = models.CharField('Цвет', max_length=50)
    size = models.CharField('Размер', max_length=50, help_text='Например: 12 см, 15 см')
    material = models.CharField('Материал', max_length=100, help_text='Атлас, репс, органза, фатин')
    attachment_type = models.CharField('Тип крепления', max_length=20, choices=ATTACHMENT_CHOICES, default='elastic')
    package_type = models.CharField('Комплектация', max_length=20, choices=PACKAGE_CHOICES, default='single')
    price = models.DecimalField('Цена', max_digits=10, decimal_places=2)
    old_price = models.DecimalField('Старая цена', max_digits=10, decimal_places=2, blank=True, null=True)
    stock = models.PositiveIntegerField('Наличие (шт.)', default=10)
    image = models.ImageField('Главное фото', upload_to='products/')
    is_new = models.BooleanField('Новинка', default=False)
    is_bestseller = models.BooleanField('Хит продаж', default=False)
    is_active = models.BooleanField('Показывать в каталоге', default=True)
    created_at = models.DateTimeField('Дата добавления', auto_now_add=True)

    class Meta:
        verbose_name = 'Товар'
        verbose_name_plural = 'Товары'
        ordering = ['-created_at']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('product_detail', kwargs={'slug': self.slug})

    @property
    def average_rating(self):
        reviews = self.reviews.all()
        if not reviews:
            return 4.8
        return round(sum(r.rating for r in reviews) / len(reviews), 1)

    @property
    def discount_percent(self):
        if self.old_price and self.old_price > self.price:
            return int((1 - self.price / self.old_price) * 100)
        return 0


class ProductImage(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='images')
    image = models.ImageField('Фото', upload_to='products/gallery/')
    alt_text = models.CharField('Подпись', max_length=150, blank=True)

    class Meta:
        verbose_name = 'Фотография товара'
        verbose_name_plural = 'Фотографии товаров'


class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='reviews', verbose_name='Пользователь'
    )
    author = models.CharField('Имя автора', max_length=100)
    rating = models.PositiveSmallIntegerField('Оценка', choices=[(i, str(i)) for i in range(1, 6)], default=5)
    text = models.TextField('Текст отзыва')
    created_at = models.DateField('Дата', auto_now_add=True)

    class Meta:
        verbose_name = 'Отзыв'
        verbose_name_plural = 'Отзывы'
        ordering = ['-created_at']
        constraints = [
            models.UniqueConstraint(fields=['product', 'user'], name='unique_user_product_review')
        ]

    def __str__(self):
        return f'{self.author} — {self.rating}★'


class Order(models.Model):
    DELIVERY_CHOICES = [
        ('courier', 'Курьером до двери'),
        ('pickup', 'Пункт выдачи (СДЭК / Почта)'),
    ]
    PAYMENT_CHOICES = [
        ('card_online', 'Онлайн-оплата картой'),
        ('on_receipt', 'При получении'),
    ]
    STATUS_CHOICES = [
        ('new', 'Новый'),
        ('processing', 'В обработке'),
        ('shipped', 'Отправлен'),
        ('done', 'Доставлен'),
        ('canceled', 'Отменён'),
    ]

    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='orders', verbose_name='Пользователь'
    )
    full_name = models.CharField('ФИО покупателя', max_length=150)
    phone = models.CharField('Телефон', max_length=30)
    email = models.EmailField('Email', blank=True)
    address = models.TextField('Адрес доставки')
    delivery_method = models.CharField('Способ доставки', max_length=20, choices=DELIVERY_CHOICES, default='pickup')
    payment_method = models.CharField('Способ оплаты', max_length=20, choices=PAYMENT_CHOICES, default='card_online')
    comment = models.TextField('Комментарий', blank=True)
    status = models.CharField('Статус', max_length=20, choices=STATUS_CHOICES, default='new')
    created_at = models.DateTimeField('Создан', auto_now_add=True)
    total_price = models.DecimalField('Сумма заказа', max_digits=10, decimal_places=2, default=0)

    class Meta:
        verbose_name = 'Заказ'
        verbose_name_plural = 'Заказы'
        ordering = ['-created_at']


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.PROTECT, verbose_name='Товар')
    price = models.DecimalField('Цена', max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField('Количество', default=1)

    @property
    def subtotal(self):
        return self.price * self.quantity

class Profile(models.Model):
    ROLE_CHOICES = [
        ('customer', 'Покупатель'),
        ('admin', 'Администратор'),
    ]

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile', verbose_name='Пользователь')
    role = models.CharField('Роль', max_length=20, choices=ROLE_CHOICES, default='customer')
    phone = models.CharField('Телефон', max_length=30, blank=True)

    class Meta:
        verbose_name = 'Профиль'
        verbose_name_plural = 'Профили'

    def __str__(self):
        return f'{self.user.username} ({self.get_role_display()})'

    @property
    def is_admin(self):
        return self.role == 'admin' or self.user.is_superuser


@receiver(post_save, sender=User)
def create_or_update_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.get_or_create(user=instance)