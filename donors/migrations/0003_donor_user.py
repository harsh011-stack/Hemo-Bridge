from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion

class Migration(migrations.Migration):
    dependencies = [
        ("donors", "0002_donationhistory"),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]
    operations = [
        migrations.AddField(model_name="donor", name="user",
            field=models.OneToOneField(null=True, blank=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="donor_profile", to=settings.AUTH_USER_MODEL)),
    ]
