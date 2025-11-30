from django.db import models
from django.core.validators import RegexValidator, MinValueValidator, MaxValueValidator
from django.contrib.auth.models import AbstractUser
from django.conf import settings
import datetime

# カテゴリ
class Category(models.Model):
    name = models.CharField(max_length=200)  # カテゴリの名前
    created_at = models.DateField(auto_now_add=True)  # 登録時の今日の日付を自動保存
    updated_at= models.DateField(auto_now=True)      # 更新時に今日の日付を自動更新

    class Meta:
        verbose_name = 'カテゴリ'
        verbose_name_plural = 'カテゴリ一覧'

    def __str__(self):
        return self.name


# 店舗
class Restaurant(models.Model):
    category_id = models.ManyToManyField(Category)  #カテゴリのID
    name = models.CharField(max_length=200)  # 店舗名
    image = models.ImageField(blank=True, default='noImage.png')  # 写真
    description = models.TextField(blank=True, null=True)  # 店舗説明
    post_code = models.CharField(max_length=8, validators=[RegexValidator(regex=r'^\d{3}-\d{4}$',message='郵便番号はハイフン区切りで入力してください（例: 123-4567）')])  # 郵便番号
    address = models.CharField(max_length=255)  # 住所
    map_iframe_url = models.TextField('マップ埋め込みURL', blank=True, null=True)  # マップ埋め込みURL
    telephone_number = models.CharField(max_length=15, validators=[RegexValidator(regex=r'^\d{2,4}-\d{2,4}-\d{3,4}$', message='電話番号はハイフン区切りで入力してください（例: 052-123-4567）')])  # 電話番号
    opening_hours = models.CharField(max_length=50)  # 営業時間
    closed_day = models.CharField(max_length=50)  # 定休日
    budget = models.IntegerField()  # 予算
    created_at = models.DateField(auto_now_add=True)  # 登録時の今日の日付を自動保存
    updated_at= models.DateField(auto_now=True)      # 更新時に今日の日付を自動更新
    average_rating = models.DecimalField(max_digits=3, decimal_places=2, default=0.0, verbose_name='レビュー平均点', null=True)

    class Meta:
        verbose_name = '店舗'
        verbose_name_plural = '店舗一覧'

    def __str__(self):
        return self.name


# レビュー
class Review(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='reviews', verbose_name='店舗')  # 店舗
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='reviews', verbose_name='ユーザー')  # 投稿者
    text = models.TextField('レビュー本文', blank=True, null=True)  # テキスト評価
    rating = models.IntegerField('評価（1〜5）', validators=[MinValueValidator(1), MaxValueValidator(5)])  # 星1~5評価
    created_at = models.DateTimeField(auto_now_add=True)  # 作成日時
    updated_at = models.DateTimeField(auto_now=True)      # 更新日時

    class Meta:
        verbose_name = 'レビュー'
        verbose_name_plural = 'レビュー一覧'
        ordering = ['-created_at']  # 新しい順に並べたい場合

    def __str__(self):
        return f"{self.user} - {self.restaurant} ({self.rating})"

# 予約
class Reservation(models.Model):
    restaurant = models.ForeignKey(Restaurant, on_delete=models.CASCADE, related_name='reservations', verbose_name='店舗')  # 店舗
    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    start_at = models.DateTimeField()  # 予約の開始日時
    people = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(30)])  # 予約人数
    created_at = models.DateField(auto_now_add=True)  # 登録時の今日の日付を自動保存
    updated_at= models.DateField(auto_now=True)      # 更新時に今日の日付を自動更新

    class Meta:
        verbose_name = '予約'
        verbose_name_plural = '予約一覧'


# ユーザー
class CustomUser(AbstractUser):
    username = None
    name = models.CharField('氏名', max_length=100)
    furigana = models.CharField('フリガナ', max_length=100)
    email = models.EmailField(unique=True)
    phone = models.CharField('電話番号', max_length=20)
    postal_code = models.CharField('郵便番号', max_length=10, blank=True)
    address = models.CharField('住所', max_length=255, blank=True)
    birthday = models.DateField('誕生日', null=True, blank=True)

    PLAN_CHOICES = [('free', '無料'), ('paid', '有料'),]
    plan = models.CharField(max_length=10, choices=PLAN_CHOICES, default='free')
    stripe_customer_id = models.CharField(max_length=255, blank=True, null=True)  # stripeのid

    USERNAME_FIELD = 'email'
    REQUIRED_FIELDS = ['name']

    def __str__(self):
        return self.name

    class Meta:
        verbose_name = 'ユーザー'
        verbose_name_plural = 'ユーザー一覧'

    
# お気に入り
class Favorite(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='favorites'
    )
    restaurant = models.ForeignKey(
        Restaurant, on_delete=models.CASCADE, related_name='favorites'
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'お気に入り'
        verbose_name_plural = 'お気に入り一覧'
        unique_together = ('user', 'restaurant')

    def __str__(self):
        return f"{self.user.name} - {self.restaurant.name}"
