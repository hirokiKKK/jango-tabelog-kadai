# core/signals.py

from django.db.models import Avg
from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from .models import Review, Restaurant 

# レビューが保存または削除されたときに呼び出される関数
@receiver([post_save, post_delete], sender=Review)
def update_restaurant_average_rating(sender, instance, **kwargs):
    # 1. 影響を受ける店舗を取得
    restaurant = instance.restaurant
    
    # 2. 💡 修正箇所: review_set を reviews に変更
    # その店舗に関連付けられた全レビューの平均を計算
    average_score = restaurant.reviews.aggregate(Avg('rating'))['rating__avg'] # 💡 rating フィールドを使用
    
    # 3. 結果を average_rating に保存
    if average_score is not None:
        restaurant.average_rating = round(average_score, 2)
    else:
        # レビューがない場合は0.0に設定
        restaurant.average_rating = 0.0

    # 4. データベースに保存 (再帰的なシグナル呼び出しを防ぐため update_fields を使用)
    restaurant.save(update_fields=['average_rating'])