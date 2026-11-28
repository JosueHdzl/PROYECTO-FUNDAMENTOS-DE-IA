from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('aspirantes', '0001_initial'),
    ]

    operations = [
        migrations.AddField(
            model_name='aspirante',
            name='nombre',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name='aspirante',
            name='apellido_paterno',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name='aspirante',
            name='apellido_materno',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name='aspirante',
            name='edad',
            field=models.PositiveSmallIntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='aspirante',
            name='estado_civil',
            field=models.CharField(blank=True, default='SOLTERO(A)', max_length=40),
        ),
        migrations.AddField(
            model_name='aspirante',
            name='discapacidad',
            field=models.CharField(blank=True, default='NINGUNA', max_length=150),
        ),
        migrations.AddField(
            model_name='aspirante',
            name='correo_electronico',
            field=models.EmailField(blank=True, max_length=150),
        ),
        migrations.AddField(
            model_name='aspirante',
            name='correo_electronico_segundo',
            field=models.EmailField(blank=True, max_length=150),
        ),
        migrations.AddField(
            model_name='aspirante',
            name='telefono_contacto',
            field=models.CharField(blank=True, max_length=25),
        ),
        migrations.AddField(
            model_name='aspirante',
            name='telefono_emergencias',
            field=models.CharField(blank=True, max_length=25),
        ),
        migrations.AddField(
            model_name='aspirante',
            name='nombre_contacto_emergencia',
            field=models.CharField(blank=True, max_length=180),
        ),
        migrations.AddField(
            model_name='aspirante',
            name='calle_numero',
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AddField(
            model_name='aspirante',
            name='colonia',
            field=models.CharField(blank=True, max_length=150),
        ),
        migrations.AddField(
            model_name='aspirante',
            name='codigo_postal',
            field=models.CharField(blank=True, max_length=12),
        ),
        migrations.AddField(
            model_name='aspirante',
            name='municipio',
            field=models.CharField(blank=True, max_length=120),
        ),
    ]
