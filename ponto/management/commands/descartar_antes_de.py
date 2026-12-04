from datetime import date

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db.models import Q

from ponto.constants import INICIO_DA_CONTAGEM
from ponto.services import descartar_antes_de
from ponto.utils import formatar_timedelta


class Command(BaseCommand):
    help = (
        'Tira do ponto as batidas e folgas anteriores a uma data (padrão: início da contagem), para que não contem '
        'falta nem extra. Sem --aplicar, só mostra o que mudaria.'
    )

    def add_arguments(self, parser):
        parser.add_argument('--data', type=date.fromisoformat, default=INICIO_DA_CONTAGEM, help='AAAA-MM-DD')
        parser.add_argument('--usuario', action='append', default=[], help='Login ou CPF; pode repetir.')
        parser.add_argument('--todos', action='store_true', help='Todos os usuários.')
        parser.add_argument('--aplicar', action='store_true', help='Grava a mudança. Sem ele, é só simulação.')

    def handle(self, *args, **options):
        if bool(options['usuario']) == options['todos']:
            raise CommandError('Informe --usuario (um ou mais) ou --todos.')
        pessoas = User.objects.select_related('perfil').order_by('first_name', 'username')
        if not options['todos']:
            escolhidas = []
            for chave in options['usuario']:
                cpf = ''.join(filter(str.isdigit, chave))
                filtro = Q(username=chave) | (Q(perfil__cpf=cpf) if len(cpf) == 11 else Q(pk__in=[]))
                pessoa = pessoas.filter(filtro).first()
                if not pessoa:
                    raise CommandError(f'Usuário não encontrado: {chave}')
                escolhidas.append(pessoa)
            pessoas = escolhidas

        data, aplicar = options['data'], options['aplicar']
        resumo = descartar_antes_de(pessoas, data, aplicar=aplicar)
        for linha in resumo.values():
            nome = linha['pessoa'].get_full_name() or linha['pessoa'].username
            texto = (
                f'{nome}: {linha["batidas"]} batidas e {linha["folgas"]} folgas antes de {data:%d/%m/%Y}; '
                f'banco de horas {formatar_timedelta(linha["saldo_antes"])}'
            )
            if aplicar:
                texto += f' → {formatar_timedelta(linha["saldo_depois"])}'
            self.stdout.write(texto)
        if aplicar:
            self.stdout.write(self.style.SUCCESS('Pronto. As batidas ficaram inativas com registro no histórico.'))
        else:
            self.stdout.write(self.style.WARNING('Simulação: nada foi gravado. Rode de novo com --aplicar.'))
