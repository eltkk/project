from django import forms

from shopapp.models import Product


class MultipleImageInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class MultipleImageField(forms.ImageField):
    def clean(self, data, initial=None):
        clean_one = super().clean
        if isinstance(data, (list, tuple)):
            return [clean_one(image, initial) for image in data]
        image = clean_one(data, initial)
        return [image] if image else []


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = "name", "price", "description", "discount", "preview"

    images = MultipleImageField(
        widget=MultipleImageInput,
        required=False,
    )


class CSVImportForm(forms.Form):
    csv_file = forms.FileField()
