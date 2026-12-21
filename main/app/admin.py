from django.contrib import admin
from .models import Category, Product, ProductImage, Review, Order, OrderItem, Profile
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.models import User

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 2


class ReviewInline(admin.TabularInline):
    model = Review
    extra = 1
    readonly_fields = ('user', 'created_at')


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ('name', 'get_categories', 'price', 'stock', 'color', 'attachment_type', 'is_new', 'is_bestseller')
    list_filter = ('categories', 'color', 'material', 'attachment_type', 'is_new', 'is_bestseller')
    prepopulated_fields = {'slug': ('name',)}
    filter_horizontal = ('categories',)   # удобный двойной список для M2M
    inlines = [ProductImageInline, ReviewInline]

    @admin.display(description='Категории')
    def get_categories(self, obj):
        return ', '.join(c.name for c in obj.categories.all()) or '—'


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('price',)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'full_name', 'phone', 'total_price', 'delivery_method', 'status', 'created_at')
    list_filter = ('status', 'delivery_method', 'payment_method')
    inlines = [OrderItemInline]

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'role', 'phone')
    list_filter = ('role',)
    search_fields = ('user__username', 'user__email')


class ProfileInline(admin.StackedInline):
    model = Profile
    can_delete = False
    verbose_name_plural = 'Профиль'


class UserAdmin(BaseUserAdmin):
    inlines = [ProfileInline]


admin.site.unregister(User)
admin.site.register(User, UserAdmin)

