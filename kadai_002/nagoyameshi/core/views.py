from django.shortcuts import render, redirect, get_object_or_404
from django.views.generic import ListView, DetailView, UpdateView, DeleteView
from .models import Restaurant, Category, CustomUser, Review, Reservation, Favorite
from django.urls import reverse, reverse_lazy
from django.views import generic
from .forms import CustomUserCreationForm, CustomUserChangeForm, ReviewForm, ReservationForm
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.decorators import login_required
from django.utils.decorators import method_decorator
from django.contrib.auth.mixins import LoginRequiredMixin
from django.utils import timezone
from django.contrib import messages
import stripe
from django.conf import settings
from django.db.models import Count 

stripe.api_key = settings.STRIPE_SECRET_KEY


# 店舗一覧
class RestaurantListView(ListView):
    model = Restaurant
    template_name = 'top.html'

    def get_queryset(self):
        queryset = super().get_queryset()
        
        queryset = queryset.annotate(
            favorite_count=Count('favorites', distinct=True) # お気に入り登録数を計算
        )

        # 検索キーワードでの絞り込み
        q = self.request.GET.get('q')
        if q:
            queryset = queryset.filter(name__icontains=q)
            
        # カテゴリでの絞り込み
        category_id = self.request.GET.get('category')
        if category_id:
            queryset = queryset.filter(category_id__id=category_id)
            
        # 予算範囲を取得
        min_budget = self.request.GET.get('min_budget')
        max_budget = self.request.GET.get('max_budget')
        
        # 予算下限での絞り込み
        if min_budget and min_budget.isdigit():
            queryset = queryset.filter(budget__gte=int(min_budget))

        # 予算上限での絞り込み
        if max_budget and max_budget.isdigit():
            queryset = queryset.filter(budget__lte=int(max_budget))
            
        # 予算・評価順での並び替え
        sort_by = self.request.GET.get('sort')
        
        if sort_by == 'budget_asc':
            # 予算が安い順（昇順）
            # 予算が同じ場合は評価が高い順、ID順で並び替え
            queryset = queryset.order_by('budget', '-average_rating', 'id') 
            
        elif sort_by == 'budget_desc':
            # 予算が高い順（降順）
            queryset = queryset.order_by('-budget', '-average_rating', 'id')
            
        elif sort_by == 'rating_desc':
            # 評価が高い順（降順）
            # 評価が同じ場合はID順で並び替え
            queryset = queryset.order_by('-average_rating', 'id') 
            
        # デフォルトはID順
        else:
            queryset = queryset.order_by('id') 
            
        return queryset
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = Category.objects.all()  # 全カテゴリをテンプレートに渡す
        return context

# 店舗詳細
class RestaurantDetailView(DetailView):
    model = Restaurant
    template_name = "restaurant_detail.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        restaurant = self.object
        
        # レビュー一覧
        reviews = Review.objects.filter(restaurant=restaurant).order_by('-created_at')
        context["reviews"] = reviews
        
        context["review_form"] = ReviewForm()
        context["reservation_form"] = ReservationForm()
        
        # レビュー分布の集計
        # 全レビュー数を取得
        total_reviews = reviews.count()
        context["total_reviews"] = total_reviews

        # 星ごとの件数を取得
        rating_counts = reviews.values('rating').annotate(count=Count('rating')).order_by('-rating')

        # テンプレートに渡すための整形
        review_distribution = []
        for rating in range(5, 0, -1):
            count = 0
            for item in rating_counts:
                if item['rating'] == rating:
                    count = item['count']
                    break
            
            # パーセンテージを計算
            percentage = round((count / total_reviews) * 100) if total_reviews > 0 else 0

            review_distribution.append({
                'rating': rating,
                'count': count,
                'percentage': percentage,
            })

        context["review_distribution"] = review_distribution
        
        # お気に入り状態をチェック
        is_favorite = False
        if self.request.user.is_authenticated:
            is_favorite = Favorite.objects.filter(
                user=self.request.user, restaurant=restaurant
            ).exists()
        context["is_favorite"] = is_favorite
        
        return context

# 新規登録
class SignUpView(generic.CreateView):
    form_class = CustomUserCreationForm
    success_url = reverse_lazy('login')
    template_name = 'accounts/signup.html'

# マイページ
class MyPageView(LoginRequiredMixin, UpdateView):
    form_class = CustomUserChangeForm
    template_name = 'accounts/mypage.html'
    success_url = reverse_lazy('mypage')

    def get_object(self, queryset=None):
        return self.request.user

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # 自分の予約一覧
        context['reservations'] = Reservation.objects.filter(
            member=self.request.user
        ).select_related('restaurant').order_by('start_at')
        # 自分のお気に入り一覧
        context['favorites'] = Favorite.objects.filter(
            user=self.request.user
        ).select_related('restaurant').order_by('-created_at')
        return context
    
# 会員情報の編集
@method_decorator(login_required, name='dispatch')
class ProfileEditView(UpdateView):
    model = CustomUser
    form_class = CustomUserChangeForm
    template_name = 'accounts/profile_edit.html'
    success_url = reverse_lazy('mypage')

    def get_object(self, queryset=None):
        return self.request.user

# レビュー投稿
@login_required
def add_review(request, pk):
    restaurant = get_object_or_404(Restaurant, pk=pk)

    # 有料会員チェック
    if request.user.plan != 'paid':
        messages.error(request, "レビュー投稿は有料会員のみ可能です。")
        return redirect('restaurant_detail', pk=pk)

    if request.method == 'POST':
        form = ReviewForm(request.POST)
        if form.is_valid():
            review = form.save(commit=False)
            review.restaurant = restaurant
            review.user = request.user
            review.save()
            messages.success(request, "レビューを投稿しました！")
        else:
            messages.error(request, "レビューの入力内容に誤りがあります。")
            
        # エラー時も成功時もPRGパターンに従い詳細ページへリダイレクト
        return redirect('restaurant_detail', pk=restaurant.pk)
    
    # GETリクエストの場合は詳細ページに戻る
    return redirect('restaurant_detail', pk=pk)

class UserIsReviewAuthorMixin(UserPassesTestMixin):
    def test_func(self):
        review = self.get_object()
        return review.user == self.request.user

# レビュー編集
class ReviewUpdateView(LoginRequiredMixin, UserIsReviewAuthorMixin, UpdateView):
    model = Review
    form_class = ReviewForm
    template_name = 'reviews/review_edit.html'

    def get_success_url(self):
        return reverse_lazy('restaurant_detail', kwargs={'pk': self.object.restaurant.pk})

# レビュー削除
class ReviewDeleteView(LoginRequiredMixin, UserIsReviewAuthorMixin, DeleteView):
    model = Review
    template_name = 'reviews/review_confirm_delete.html'

    def get_success_url(self):
        return reverse_lazy('restaurant_detail', kwargs={'pk': self.object.restaurant.pk})

 
# 店舗予約
@login_required
def make_reservation(request, pk):
    restaurant = get_object_or_404(Restaurant, pk=pk)

    if request.user.plan != 'paid':
        messages.error(request, "予約機能は有料会員限定です。")
        return redirect('plan_checkout')

    if request.method == "POST":
        form = ReservationForm(request.POST)
        if form.is_valid():
            reservation = form.save(commit=False)
            reservation.member = request.user
            reservation.restaurant = restaurant
            reservation.save()
            messages.success(request, "予約が完了しました！")
        else:
            messages.error(request, "予約の入力内容に誤りがあります。")
    
    return redirect('restaurant_detail', pk=pk)


# 店舗予約の編集
class ReservationUpdateView(LoginRequiredMixin, UpdateView):
    model = Reservation
    form_class = ReservationForm
    template_name = 'reservations/reservation_edit.html'

    def get_queryset(self):
        return Reservation.objects.filter(member=self.request.user)

    def get_success_url(self):
        return reverse_lazy('mypage')

# 店舗予約の削除
class ReservationDeleteView(LoginRequiredMixin, UserPassesTestMixin, DeleteView):
    model = Reservation
    template_name = 'reservations/reservation_confirm_delete.html'
    success_url = reverse_lazy('mypage')

    def test_func(self):
        return self.get_object().member == self.request.user

# お気に入り登録
@login_required
def toggle_favorite(request, pk):
    restaurant = get_object_or_404(Restaurant, pk=pk)
    favorite, created = Favorite.objects.get_or_create(user=request.user, restaurant=restaurant)

    if not created:
        favorite.delete()
        messages.info(request, f"{restaurant.name} をお気に入りから削除しました。")
    else:
        messages.success(request, f"{restaurant.name} をお気に入りに追加しました。")

    return redirect('restaurant_detail', pk=restaurant.pk)

# 有料会員
@login_required
def create_checkout_session(request):
    user = request.user

    stripe.api_key = settings.STRIPE_SECRET_KEY

    if not user.stripe_customer_id:
        customer = stripe.Customer.create(
            email=user.email,
            name=user.name,
        )
        user.stripe_customer_id = customer.id
        user.save()

    checkout_session = stripe.checkout.Session.create(
        customer=user.stripe_customer_id,
        payment_method_types=['card'],
        line_items=[{
            'price': settings.STRIPE_PRICE_ID,
            'quantity': 1,
        }],
        mode='subscription',
        success_url=request.build_absolute_uri('/accounts/plan/success/'),
        cancel_url=request.build_absolute_uri('/accounts/mypage/'),
    )

    return redirect(checkout_session.url, code=303)


@login_required
def plan_success(request):
    user = request.user
    user.plan = 'paid'
    user.save()
    messages.success(request, "有料会員登録が完了しました！ありがとうございます。")
    return render(request, 'accounts/plan_success.html')


# 有料会員の退会
@login_required
def cancel_subscription(request):
    """有料会員の退会処理"""
    user = request.user

    if user.plan != 'paid':
        messages.warning(request, "すでに無料プランです。")
        return redirect('mypage')

    try:
        if hasattr(user, 'stripe_subscription_id') and user.stripe_subscription_id:
            stripe.Subscription.delete(user.stripe_subscription_id)

        user.plan = 'free'
        user.stripe_subscription_id = None
        user.save()

        messages.success(request, "有料プランを解約し、無料プランに戻りました。")

    except Exception as e:
        messages.error(request, f"退会処理中にエラーが発生しました: {e}")

    return redirect('mypage')

# 有料会員決済方法の変更
@login_required
def update_payment_method(request):
    user = request.user
    if not user.stripe_customer_id:
        messages.error(request, "決済情報を管理するための有料会員情報が見つかりません。")
        return redirect('mypage')

    stripe.api_key = settings.STRIPE_SECRET_KEY

    session = stripe.billing_portal.Session.create(
        customer=user.stripe_customer_id,
        return_url=request.build_absolute_uri(reverse('mypage')),
    )

    return redirect(session.url)