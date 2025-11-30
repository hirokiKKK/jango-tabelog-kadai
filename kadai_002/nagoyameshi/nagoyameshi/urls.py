"""
URL configuration for nagoyameshi project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
"""
from django.contrib import admin
from django.urls import path, include
from core import views 
from django.contrib.auth import views as auth_views
from django.conf import settings
from django.conf.urls.static import static
# 必要なクラスビューのみをインポート（冗長な 'from django.urls import path' は削除）
from core.views import (
    SignUpView, MyPageView, ProfileEditView, 
    ReviewUpdateView, ReviewDeleteView, 
    ReservationUpdateView, ReservationDeleteView
)

urlpatterns = [
    path('admin/', admin.site.urls), # 管理画面
    path('', views.RestaurantListView.as_view(), name="top"), # トップページ
    
    # 店舗関連
    path('restaurants/<int:pk>/', views.RestaurantDetailView.as_view(), name='restaurant_detail'), # 店舗詳細
    path('restaurants/<int:pk>/review/', views.add_review, name='add_review'),  # レビュー投稿
    path('restaurants/<int:pk>/favorite/', views.toggle_favorite, name='toggle_favorite'),  # お気に入りの登録
    
    # 予約投稿パスを 'restaurants/' に統一して修正
    path('restaurants/<int:pk>/reserve/', views.make_reservation, name='make_reservation'), # 予約投稿

    # 認証・アカウント関連
    path('accounts/login/', auth_views.LoginView.as_view(), name='login'),  # ログイン
    path('accounts/logout/', auth_views.LogoutView.as_view(next_page='top'), name='logout'),  # ログアウト
    path('accounts/signup/', SignUpView.as_view(), name='signup'),  # 新規登録
    path('accounts/mypage/', MyPageView.as_view(), name='mypage'),  # マイページ (クラスビューを使用)
    path('accounts/mypage/edit', ProfileEditView.as_view(), name='profile_edit'),  # 会員情報の編集
    path('accounts/password_change/', auth_views.PasswordChangeView.as_view(template_name='accounts/password_change.html'), name='password_change'),  # パスワード変更
    path('accounts/password_change/done/', auth_views.PasswordChangeDoneView.as_view(template_name='accounts/password_change_done.html'), name='password_change_done'),  # パスワード変更完了
    
    # 有料会員関連
    path('accounts/plan/checkout/', views.create_checkout_session, name='plan_checkout'),  # 有料会員登録の決済
    path('accounts/plan/success/', views.plan_success, name='plan_success'),  # 有料会員登録の完了
    path("cancel-subscription/", views.cancel_subscription, name="cancel_subscription"),  # 有料会員の退会
    path('update-payment/', views.update_payment_method, name='update_payment_method'),  # 有料会員の決済方法変更
    
    # レビュー編集・削除
    path('review/<int:pk>/edit/', ReviewUpdateView.as_view(), name='review_edit'),  # レビュー編集
    path('review/<int:pk>/delete/', ReviewDeleteView.as_view(), name='review_delete'),  # レビュー削除
    
    # 予約編集・削除
    path('reservations/<int:pk>/edit/', ReservationUpdateView.as_view(), name='reservation_edit'),  # 店舗予約の編集
    path('reservations/<int:pk>/delete/', ReservationDeleteView.as_view(), name='reservation_delete'),  # 店舗予約の削除
]


if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)