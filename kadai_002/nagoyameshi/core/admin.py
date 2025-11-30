from django.contrib import admin, messages
from .models import Category,Restaurant,Review,Reservation
from django.utils.safestring import mark_safe
from django.conf import settings
from .models import CustomUser, Favorite
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html
from django.urls import reverse, path
from django.shortcuts import redirect

# カテゴリ
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('id', 'name', 'created_at', 'updated_at')
    search_fields = ('name',)
admin.site.register(Category, CategoryAdmin)


# 店舗
class RestaurantAdmin(admin.ModelAdmin):
    list_display = ('id', 'get_category_id', 'name', 'image_tag', 'description', 'post_code', 'address', 'map_iframe_url', 'telephone_number', 'opening_hours', 'closed_day', 'budget', 'created_at', 'updated_at', 'average_rating')
    search_fields = ('name',)
    list_filter = ('category_id',)

    def image_tag(self, obj):
        if obj.image:
            return mark_safe(f'<img src="{obj.image.url}" style="width:100px; height:auto;">')
        return mark_safe(f'<img src="{settings.MEDIA_URL}noImage.png" style="width:100px; height:auto;">')
    
    def get_category_id(self, obj):
        return ", ".join([c.name for c in obj.category_id.all()])
    get_category_id.short_description = 'カテゴリ'
admin.site.register(Restaurant, RestaurantAdmin)


# レビュー
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('id', 'restaurant', 'user', 'text', 'rating', 'created_at', 'updated_at')
    search_fields = ('restaurant__name',)

    def user_id_value(self, obj):
        return obj.user.id
    user_id_value.short_description = '会員ID'
    
admin.site.register(Review, ReviewAdmin)


# 予約
class ReservationAdmin(admin.ModelAdmin):
    list_display = (
        'id', 'restaurant', 'member_name', 'start_at',
        'people', 'created_at', 'updated_at'
    )
    search_fields = ('restaurant__name', 'member__name')  # 検索対象にも氏名を追加可

    def member_name(self, obj):
        return obj.member.name  # CustomUser の氏名
    member_name.short_description = '会員名'

admin.site.register(Reservation, ReservationAdmin)


# ユーザー
@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    model = CustomUser

    # 一覧表示カラム
    list_display = ('email', 'name', 'display_plan', 'is_staff', '退会ボタン')
    list_filter = ('plan', 'is_staff', 'is_superuser', 'is_active', 'groups')

    # 会員プランを見やすく表示
    def display_plan(self, obj):
        return "有料" if obj.plan == "paid" else "無料"
    display_plan.short_description = "会員プラン"

    # 🔽 退会ボタンを追加（有料会員のみ表示）
    def 退会ボタン(self, obj):
        if obj.plan == 'paid':
            return format_html(
                '<a class="button" href="{}">退会</a>',
                reverse('admin:core_customuser_retire', args=[obj.pk])
            )
        return '—'
    退会ボタン.short_description = '退会'
    退会ボタン.allow_tags = True

    # 詳細画面など
    fieldsets = (
        (None, {'fields': ('email', 'name', 'password')}),
        ('個人情報', {'fields': ('furigana', 'phone', 'postal_code', 'address', 'birthday')}),
        ('会員プラン', {'fields': ('plan',)}),
        ('権限', {'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')}),
        ('重要日付', {'fields': ('last_login', 'date_joined')}),
    )

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('email', 'name', 'password1', 'password2'),
        }),
    )

    search_fields = ('email', 'name')
    ordering = ('email',)


    # 退会ボタン用のURL登録
    def get_urls(self):
        urls = super().get_urls()
        custom_urls = [
            path(
                '<int:user_id>/retire/',
                self.admin_site.admin_view(self.retire_user),
                name='core_customuser_retire',
            ),
        ]
        return custom_urls + urls

    # 退会処理
    def retire_user(self, request, user_id):
        user = CustomUser.objects.get(pk=user_id)
        user.plan = 'free'
        user.save()
        messages.success(request, f"{user.name} さんを無料プランに変更しました。")
        return redirect('admin:core_customuser_changelist')


# お気に入り管理画面
@admin.register(Favorite)
class FavoriteAdmin(admin.ModelAdmin):
    list_display = ('id', 'user', 'restaurant', 'created_at')
    list_filter = ('created_at',)
    search_fields = ('user__name', 'restaurant__name')
    ordering = ('-created_at',)