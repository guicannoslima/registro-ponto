"""Correção única: o sábado de 28/11/2026 deixa de cobrar horas de quem tinha jornada com sábado.

As jornadas foram criadas com horário no sábado, mas a empresa não trabalha no sábado: o que for feito
nesse dia é hora extra. As jornadas já foram corrigidas e as pessoas revinculadas, só que o vínculo que valia
em 28/11/2026 guardava a cópia antiga dos horários e cobrava esse sábado como falta.

Para não mexer em nenhum outro dia, cada vínculo afetado ganha um vínculo que começa em 28/11/2026 com a
mesma jornada e os mesmos horários, sem o sábado. O que vem antes fica como estava.
"""

from datetime import date

from django.db import migrations

DIA = date(2026, 11, 28)
SABADO = str(DIA.weekday())


def tirar_o_sabado_do_dia(apps, schema_editor):
    Perfil = apps.get_model('ponto', 'Perfil')
    VinculoJornada = apps.get_model('ponto', 'VinculoJornada')
    banco = schema_editor.connection.alias
    for perfil in Perfil.objects.using(banco).all():
        vinculo = VinculoJornada.objects.using(banco).filter(perfil=perfil, inicio__lte=DIA).order_by('-inicio').first()
        horarios = vinculo.semana.get(SABADO) if vinculo else None
        if not (horarios and horarios[0]):
            continue
        VinculoJornada.objects.using(banco).update_or_create(
            perfil=perfil,
            inicio=DIA,
            defaults={
                'jornada_id': vinculo.jornada_id,
                'nome': vinculo.nome,
                'semana': {dia: horas for dia, horas in vinculo.semana.items() if dia != SABADO},
            },
        )


class Migration(migrations.Migration):
    dependencies = [('ponto', '0015_funcao_lembretes_ponto')]
    operations = [migrations.RunPython(tirar_o_sabado_do_dia, migrations.RunPython.noop)]
