from django import forms


class CustomModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(forms.ModelForm, self).__init__(*args, **kwargs)

        icons = getattr(self.Meta, 'icons', {})

        for name, field in self.fields.items():
            if isinstance(field.widget, (forms.RadioSelect, forms.CheckboxSelectMultiple)):
                css_class = 'choice-list'
            elif isinstance(field.widget, forms.CheckboxInput):
                css_class = 'form-check-input'
            elif isinstance(field.widget, (forms.Select, forms.SelectMultiple)):
                css_class = 'form-select'
            else:
                css_class = 'form-control'
            field.widget.attrs.update({'class': css_class})
            field.widget_name = field.widget.__class__.__name__

            sublabels = getattr(self.Meta, 'sublabels', None)
            field.subheader = sublabels.get(name) if sublabels else None
            field.icon = icons.get(name, '')
