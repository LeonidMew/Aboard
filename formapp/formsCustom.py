from django import forms

class CustomModelForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        super(forms.ModelForm, self).__init__(*args, **kwargs)

        icons = getattr(self.Meta, 'icons', {})

        for name, field in self.fields.items():
            field.widget.attrs.update({'class': 'form-control'})
            
            # Get the model field to get its true type, not the form field's type
            #model_field = self._meta.model._meta.get_field(name)
            #field.testprop = model_field.__class__.__name__
            field.widget_name = field.widget.__class__.__name__

            sublabels = getattr(self.Meta, 'sublabels', None)
            if sublabels:
                field.subheader = sublabels.get(name)
            else:
                field.subheader = None

            field.icon = icons.get(name,'')

