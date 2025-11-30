from django import forms
from .models import CustomUser, Review, Reservation
from django.contrib.auth.forms import UserCreationForm, AuthenticationForm
from django.contrib.auth import get_user_model
from django.utils import timezone
import datetime

# ユーザー新規登録
class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = CustomUser
        fields = (
            'name',
            'furigana',
            'email',
            'phone',
            'postal_code',
            'address',
            'birthday',
        )

class EmailAuthenticationForm(AuthenticationForm):
    username = forms.EmailField(label="メールアドレス")

# ユーザー情報更新
User = get_user_model()
class CustomUserChangeForm(forms.ModelForm):
    class Meta:
        model = User
        fields = (
            'name',
            'furigana',
            'email',
            'phone',
            'postal_code',
            'address',
            'birthday',
        )

# レビュー投稿
class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ['text', 'rating']
        widgets = {
            'text': forms.Textarea(attrs={'rows': 4}),
            'rating': forms.NumberInput(attrs={'min': 1, 'max': 5}),
        }

# 店舗予約 (再々修正：確実な0分/30分選択肢のために日時を分離)
class ReservationForm(forms.ModelForm):
    TIME_CHOICES = [(f"{h:02d}:{m:02d}", f"{h:02d}:{m:02d}")
                    for h in range(0, 24) # 0時から23時まで
                    for m in (0, 30)]

    date = forms.DateField(
        label='予約日',
        widget=forms.DateInput(attrs={'type': 'date', 'id': 'id_date'})
    )
    
    time = forms.ChoiceField(
        label='予約時間',
        choices=TIME_CHOICES,
        widget=forms.Select(attrs={'id': 'id_time'})
    )
    
    people = forms.IntegerField(
        label='人数',
        widget=forms.NumberInput(
            attrs={
                'min': '1',  # フロントエンドのバリデーション
                'value': '1',
                'required': True
            }
        )
    )

    class Meta:
        model = Reservation
        fields = ['people'] # start_at は clean() で構築

    def clean(self):
        cleaned_data = super().clean()
        date = cleaned_data.get('date')
        time_str = cleaned_data.get('time')
        people = cleaned_data.get('people')
        
        # 1. 人数チェック (0以下は不可)
        if people is not None and people < 1:
            self.add_error('people', '人数は1人以上で入力してください。')
            
        # 2. 日時チェック (過去日時チェック)
        if date and time_str:
            try:
                # dateとtimeを結合して datetime オブジェクトを作成
                hour, minute = map(int, time_str.split(':'))
                start_at = datetime.datetime.combine(date, datetime.time(hour, minute))
                start_at = timezone.make_aware(start_at)

                # 過去日時チェック
                if start_at < timezone.now():
                    raise forms.ValidationError('過去の日時は予約できません。') 
                
                cleaned_data['start_at'] = start_at
            except ValueError:
                raise forms.ValidationError('予約日時の形式が正しくありません。')
        
        return cleaned_data

    def save(self, commit=True):
        # clean()で生成した start_at をインスタンスにセット
        instance = super().save(commit=False)
        instance.start_at = self.cleaned_data['start_at']
        if commit:
            instance.save()
        return instance