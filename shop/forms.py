from django import forms
from .models import Product, Category
from django.utils.text import slugify

class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ['category', 'name', 'slug', 'description', 'price', 'stock', 
                 'condition', 'brand', 'model_number', 'warranty_months', 'image', 'is_available']
        widgets = {
            'category': forms.Select(attrs={'class': 'form-control'}),
            'name': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'slug': forms.TextInput(attrs={'class': 'form-control', 'help_text': 'Leave blank to auto-generate from name'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 5, 'required': True}),
            'price': forms.NumberInput(attrs={'class': 'form-control', 'step': '0.01', 'required': True}),
            'stock': forms.NumberInput(attrs={'class': 'form-control', 'required': True}),
            'condition': forms.Select(attrs={'class': 'form-control'}, choices=Product.CONDITION_CHOICES),
            'brand': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'model_number': forms.TextInput(attrs={'class': 'form-control'}),
            'warranty_months': forms.NumberInput(attrs={'class': 'form-control'}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
            'is_available': forms.CheckboxInput(attrs={'class': 'form-check-input'}),
        }
    
    def clean_slug(self):
        slug = self.cleaned_data.get('slug')
        name = self.cleaned_data.get('name')
        
        # If slug is empty, generate from name
        if not slug and name:
            slug = slugify(name)
        
        # Check for duplicates
        product_id = self.instance.id if self.instance else None
        if Product.objects.filter(slug=slug).exclude(id=product_id).exists():
            raise forms.ValidationError(f'Slug "{slug}" already exists. Please use a different slug.')
        
        return slug
    
    def clean_stock(self):
        stock = self.cleaned_data.get('stock')
        if stock is not None and stock < 0:
            raise forms.ValidationError('Stock cannot be negative')
        return stock
    
    def clean_price(self):
        price = self.cleaned_data.get('price')
        if price is not None and price <= 0:
            raise forms.ValidationError('Price must be greater than 0')
        return price
    
    def clean(self):
        cleaned_data = super().clean()
        stock = cleaned_data.get('stock', 0)
        
        # Auto-set is_available based on stock
        if 'is_available' in cleaned_data:
            # Override is_available based on stock
            cleaned_data['is_available'] = stock > 0
        
        return cleaned_data
    
    def save(self, commit=True):
        product = super().save(commit=False)
        # Ensure is_available is set based on stock
        product.is_available = product.stock > 0
        if commit:
            product.save()
        return product


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ['name', 'slug', 'description', 'image']
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control', 'required': True}),
            'slug': forms.TextInput(attrs={'class': 'form-control', 'help_text': 'Leave blank to auto-generate from name'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
            'image': forms.FileInput(attrs={'class': 'form-control'}),
        }
    
    def clean_slug(self):
        slug = self.cleaned_data.get('slug')
        name = self.cleaned_data.get('name')
        
        # If slug is empty, generate from name
        if not slug and name:
            slug = slugify(name)
        elif not slug and not name:
            raise forms.ValidationError('Either name or slug is required')
        
        # Check for duplicates
        category_id = self.instance.id if self.instance else None
        if Category.objects.filter(slug=slug).exclude(id=category_id).exists():
            raise forms.ValidationError(f'Slug "{slug}" already exists. Please use a different slug.')
        
        return slug
    
    def clean_name(self):
        name = self.cleaned_data.get('name')
        if name:
            # Check for duplicate names
            category_id = self.instance.id if self.instance else None
            if Category.objects.filter(name=name).exclude(id=category_id).exists():
                raise forms.ValidationError(f'Category "{name}" already exists.')
        return name