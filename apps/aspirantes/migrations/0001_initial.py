import apps.aspirantes.models
import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name='Aspirante',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('folio', models.CharField(default=apps.aspirantes.models.generar_folio_utsc, max_length=24, unique=True)),
                ('hash_integridad', models.CharField(blank=True, max_length=64)),
                ('acepto_privacidad', models.BooleanField(default=False)),
                ('fecha_aceptacion_privacidad', models.DateTimeField(blank=True, null=True)),
                ('curp', models.CharField(blank=True, max_length=18, null=True, unique=True)),
                ('nombre_completo', models.CharField(blank=True, max_length=200)),
                ('fecha_nacimiento', models.DateField(blank=True, null=True)),
                ('sexo', models.CharField(blank=True, max_length=20)),
                ('domicilio_ine', models.TextField(blank=True)),
                ('domicilio_comprobante', models.TextField(blank=True)),
                ('paso_actual', models.PositiveSmallIntegerField(default=1)),
                ('estatus_general', models.CharField(choices=[('EN_PROCESO', 'En Proceso de Captura'), ('APROBADO_AUTO', 'Aprobado Automaticamente por IA'), ('REVISION_MANUAL', 'En Revision Manual por Servicios Escolares'), ('RECHAZADO', 'Rechazado - Requiere Recaptura'), ('APROBADO_MANUAL', 'Aprobado Manualmente por Mesa Forense')], default='EN_PROCESO', max_length=24)),
                ('puntaje_integridad', models.FloatField(default=0.0)),
                ('desglose_puntaje_json', models.JSONField(default=dict)),
                ('codigo_qr', models.ImageField(blank=True, null=True, upload_to='qrs/')),
                ('creado_en', models.DateTimeField(auto_now_add=True)),
                ('actualizado_en', models.DateTimeField(auto_now=True)),
                ('user', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='aspirante', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Aspirante',
                'verbose_name_plural': 'Aspirantes',
                'ordering': ['-actualizado_en'],
            },
        ),
        migrations.CreateModel(
            name='AuditoriaDictamen',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('accion', models.CharField(choices=[('APROBADO_MANUAL', 'Aprobado Manualmente'), ('RECHAZADO_MANUAL', 'Rechazado Manualmente'), ('SOLICITUD_RECARGA', 'Solicitud de Recarga Documental')], max_length=32)),
                ('observaciones', models.TextField(blank=True)),
                ('fecha', models.DateTimeField(auto_now_add=True)),
                ('aspirante', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='auditorias', to='aspirantes.aspirante')),
                ('revisor', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Auditoria de Dictamen',
                'verbose_name_plural': 'Auditorias de Dictamen',
                'ordering': ['-fecha'],
            },
        ),
        migrations.CreateModel(
            name='ValidacionBiometrica',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('foto_selfie', models.ImageField(upload_to='selfies/')),
                ('rostro_ine_recortado', models.ImageField(blank=True, null=True, upload_to='rostros/')),
                ('distancia_coseno', models.FloatField(default=1.0)),
                ('similitud_porcentaje', models.FloatField(default=0.0)),
                ('umbral_utilizado', models.FloatField(default=0.68)),
                ('coincide', models.BooleanField(default=False)),
                ('diagnostico_json', models.JSONField(default=dict)),
                ('actualizado_en', models.DateTimeField(auto_now=True)),
                ('aspirante', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='biometria', to='aspirantes.aspirante')),
            ],
            options={
                'verbose_name': 'Validacion Biometrica',
                'verbose_name_plural': 'Validaciones Biometricas',
            },
        ),
        migrations.CreateModel(
            name='DocumentoExpediente',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('tipo_documento', models.CharField(choices=[('INE_ANVERSO', 'Credencial INE (Anverso / Frente)'), ('INE_REVERSO', 'Credencial INE (Reverso)'), ('ACTA_NACIMIENTO', 'Acta de Nacimiento Certificada'), ('CURP', 'Constancia Oficial CURP (RENAPO)'), ('COMPROBANTE_DOMICILIO', 'Comprobante de Domicilio Reciente')], max_length=32)),
                ('archivo_original', models.FileField(upload_to='originales/')),
                ('archivo_enderezado', models.ImageField(blank=True, null=True, upload_to='enderezados/')),
                ('archivo_auditado_xai', models.ImageField(blank=True, null=True, upload_to='auditados_xai/')),
                ('estatus_validacion', models.CharField(choices=[('VALIDO', 'Documento Valido y Verificado'), ('RECHAZADO_CALIDAD', 'Rechazado por Calidad Visual o Desenfoque'), ('RECHAZADO_TIPO', 'Rechazado por Tipo Documental Incorrecto'), ('DISCREPANCIA_DATOS', 'Discrepancia de Identidad contra INE Ancla'), ('DUDOSO', 'Dudoso - Anomalia Forense para Revision')], default='DUDOSO', max_length=32)),
                ('confianza_ia', models.FloatField(default=0.0)),
                ('puntaje_calidad', models.FloatField(default=0.0)),
                ('anomalia_ela', models.FloatField(default=0.0)),
                ('texto_extraido', models.TextField(blank=True)),
                ('diagnostico_json', models.JSONField(default=dict)),
                ('intentos', models.PositiveSmallIntegerField(default=1)),
                ('actualizado_en', models.DateTimeField(auto_now=True)),
                ('aspirante', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='documentos', to='aspirantes.aspirante')),
            ],
            options={
                'verbose_name': 'Documento de Expediente',
                'verbose_name_plural': 'Documentos de Expediente',
                'ordering': ['id'],
                'unique_together': {('aspirante', 'tipo_documento')},
            },
        ),
    ]
