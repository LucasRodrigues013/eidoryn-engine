"""Hypothetical QA only. Never submits to official inbox or changes campaign."""
import copy, json, shutil, tempfile, hashlib
from pathlib import Path
from eidoryn import github_store as g, excellence as e
from eidoryn.core import RuleError
ROOT=Path(__file__).resolve().parents[3]
HERE=Path(__file__).resolve().parent
AUTH="SIMULAÇÃO A: procurar pouso; descansar, explorar comércio, conversar com Barek e estudar com autorização; enviar notícia a Brena, participar de música se convidado e ajudar em ações ordinárias; permitir despesas comuns e segunda diária, sem missão, revelação de CREATION ou compromisso estratégico; parar na manhã de 26 Brotar."
ALT="SIMULAÇÃO B: não investigar nem procurar Barek, passear pelas margens públicas, comer provisões e conhecer caminhos; parar antes de decidir sair do povoado."
def clone(root):
    shutil.copytree(ROOT,root,ignore=shutil.ignore_patterns('.git','__pycache__'))
def scene(title,objective,change,repercussion,mode='IMERSAO'):
    return dict(title=title,objective=objective,change=change,repercussion=repercussion,mode=mode)
def thread(t,stage,change,evidence):
    return dict(thread=t,stage=stage,change=change,evidence=evidence)
def menu(kind,auth):
    if kind=='authorized_continuation':
        return dict(status='CONTINUATION_AUTHORIZED',selected=None,free_action=True,options=[],authorization_literal=auth)
    opts=[
      dict(id='orvald',intent='Retomar a ligação com Orvald e combinar a chave/reserva',gain='Preservar vínculos e resolver hospedagem',risk='Tempo de viagem e disponibilidade do transporte incertos',consequence='Rumo de retorno, sem compromisso de longo prazo'),
      dict(id='oficios',intent='Permanecer para conhecer ofícios e estudar artes locais permitidas',gain='Aprendizado e contatos',risk='Acesso e interesse dos artífices não garantidos',consequence='Vida local e exploração técnica'),
      dict(id='horizonte',intent='Consultar caminhos públicos para conhecer outro povoado',gain='Exploração e novas culturas',risk='Rotas e condições ainda precisam ser verificadas',consequence='Possível nova viagem após escolha'),
      dict(id='musica',intent='Explorar oportunidades musicais e convivência',gain='Vínculos e experiências artísticas',risk='Convites e renda incertos',consequence='Possível colaboração sem contrato automático')]
    return dict(status='PROPOSTA_NAO_SELECIONADA',selected=None,free_action=True,options=opts)
def add_character(s,name,role,change=''):
    if not any(x['name']==name for x in s['characters']):
        s['characters'].append(dict(name=name,role=role,notable_change=change))
def change_character(s,name,note):
    next(x for x in s['characters'] if x['name']==name)['notable_change']=note
def common(root,tag,n,title,start_date,end_date,end_day,time,loc,state,scenes,knowledge,events,locations,dimensions,threads,stop,auth):
    h,_,_,old,oldmenu,_=g.load_head(root)
    s=copy.deepcopy(old); ch=f'cap{n:03}'
    # Recover confirmed historical contacts missing from the latest incremental list,
    # not new encounters. Keep the source and distinct historical branch.
    for rel in g.packet(root)['canonical_context']['player_relationships']:
        add_character(s,rel['name'],rel['type'],'Recuperado do checkpoint cap001: '+rel['basis'])
    s['chapter'].update(id=ch,title=title,narrative_day_index=end_day,fictional_calendar=dict(day=start_date,month='Brotar',year=843,season='Primavera'))
    s['last_scene']=dict(scene_id=ch+'_scene'+str(len(scenes)).zfill(2),title=scenes[-1]['title'],fictional_date=f'{end_date} de Brotar de 843',local_time=time,location=loc,protagonist_state=state,next_scene_not_started=True)
    s['episode_timing']=dict(date=f'{end_date} de Brotar de 843',season='Primavera',day=end_day,continent='Ildara',region='Valemir',city='Três Moinhos (povoado)',locality='Três Moinhos',opening=old['last_scene'],closing=s['last_scene'])
    s['scene_sequence']=[dict(scene_id=ch+'_scene'+str(i+1).zfill(2),title=x['title'],source='prosa experimental; consultar HUD para tempo e local') for i,x in enumerate(scenes)]
    s['new_knowledge'].extend(knowledge); s['events'].extend(events); s['authorized_actions_in_order'].append(auth+' | '+title)
    for place in locations:
        if place not in s['discovered_locations']: s['discovered_locations'].append(place)
    s['editorial_direction_sha256']=h['sources']['editorial']['sha256']
    s['characters_new']=[]
    prose=(HERE/(tag+'.md')).read_text()
    start=old.get('editorial_metrics',{}).get('end_day',old['chapter']['narrative_day_index'])
    slices=[dict(day=start,line=1)]
    if end_day!=start:
        line=next(i for i,l in enumerate(prose.splitlines(),1) if l.startswith('*'+str(end_date)+' de Brotar') and 'Dia '+str(end_day) in l)
        slices.append(dict(day=end_day,line=line-1))
    reviews={
      'narrative_pacing':'Rotinas breves; cenas centrais e transição de dia marcadas; sem quota.',
      'scene_director':'Objetivo, mudança e repercussão por cena: '+', '.join(x['title'] for x in scenes),
      'character_intelligence':'Pessoas agem por motivos próprios; diálogo situado; contatos recuperados sem afirmar reencontro.',
      'epic_director':'Revisar poder, sensorialidade e contexto; não exigir combate; respeitar manifestações demonstradas.',
      'plot_progression':'Fios classificados por evidência; investigação pode seguir sem protagonista; sem resposta mítica inventada.',
      'literary_qa':'Leitura da prosa e confronto com RESUME; diagnóstico lexical não garante qualidade.',
      'chapter_composer':'Agrupamento por mudança de experiência; parar apenas no limite da autorização hipotética.'}
    a=dict(editorial_version='1.6',powers_preserved=True,agency_preserved=True,intent=auth,time_interval=old['last_scene']['fictional_date']+' '+old['last_scene']['local_time']+' até '+s['last_scene']['fictional_date']+' '+time,material_progress='; '.join(events),stop_reason=stop,inventory_changes=[],knowledge_changes=knowledge,relationship_changes=[],world_changes=events,resolved_threads=[],excellence=dict(mode='IMERSAO',day_slices=slices,scenes=scenes,dimensions=dimensions,plot_threads=threads,stop_kind=stop,module_reviews=reviews,revision_notes='Separar testemunho de fato, recuperar contatos do checkpoint, manter saldos anteriores e limites de técnica. Revisão semântica posterior separada do teste estrutural.'))
    flags=e.literary_qa(prose)['legacy_flags']
    if flags: a['reviewed_flags']=flags
    choice=dict(literal=auth,source='SYNTHETIC_TEST_ONLY; no player selection or canon',receipt_type='OPERATOR_CAPTURE_ONLY',menu_sha256=h['resume_cursor']['menu']['sha256'],option='continue' if not oldmenu['options'] else 'free',intent=auth)
    return dict(schema='eidoryn/chapter-submission/1.0',expected_head_sha256=h['head_sha256'],chapter=ch,canon_promotion=False,choice=choice,prose=prose,snapshot=s,next_menu=menu(stop,auth),audit=a)
def replace_thread(sub,old,new):
    s=sub['snapshot']
    if old in s['open_threads']:
        s['open_threads'].remove(old); s['open_threads'].append(new); sub['audit']['resolved_threads'].append(old)
def make_a25(root):
    x=common(root,'A25',25,'A casa que guardava o rio',24,25,9,'06:50','Casa de hóspedes, Três Moinhos, Valemir, Ildara','Saudável, armadura e anel ao alcance/equipamento preservado; quarto contratado por uma noite, nenhuma missão.',[scene('A casa que guardava o rio','Encontrar pouso e conhecer a vida local','Hospedagem contratada, contatos Merna e Nilo','Base local e lembrança de Orvald'),scene('O primeiro rumor da manhã','Descansar','Despertou no novo pouso','Próxima manhã disponível','NATURAL')],['Merna e Nilo administram/trabalham na casa de hóspedes; canção doméstica local ouvida.','Equipe de vistoria mencionada no comércio; conexão com aviso de Isera não confirmada.'],['Pouso de uma noite contratado e pago, jantar incluído; chave com tira azul sob custódia temporária. Comprou pão; comeu.','Descansou em Três Moinhos até 06h50 do dia 25.'],['Casa de hóspedes de Três Moinhos','Comércio de Três Moinhos'],['relationships','location','rest'],[thread('pertencimento','progress','Base local e novos contatos','Cap25, Merna e Nilo'),thread('canais','held','Relato de vistoria ainda não associado a Isera','Cap25, comércio'),thread('música','promise','Canção doméstica','Cap25, Nilo')],'authorized_continuation',AUTH)
    s=x['snapshot']; i=s['inventory_and_economy']
    for name,role in [('Merna','hospedeira pragmática'),('Nilo','trabalhador da hospedaria')]: add_character(s,name,role,'Primeiro contato experimental'); s['characters_new'].append(name)
    i['stay']+=' | Teste: uma noite em Três Moinhos, 24–25 Brotar, paga; não encerra reserva em Orvald.'
    i['payment']='Diária e pão pagos; quantias não fixadas.'
    i['current_delta'].update(day='25 Brotar 843 06:50',third_party_documents='Chave temporária com tira azul da hospedaria de Três Moinhos; chave de Orvald retida; foco Isera devolvido anteriormente.')
    x['audit']['inventory_changes']=['Chave temporária emprestada, não propriedade; diária e pão pagos, saldo desconhecido.']; x['audit']['relationship_changes']=['Merna e Nilo conhecidos; Tessa, Malvi e Soren recuperados do checkpoint, não reencontrados.']
    replace_thread(x,'Barek ainda não encontrado; alojamento não contratado; próximo menu não selecionado.','Barek ainda não encontrado; pouso de uma noite contratado; próxima direção sem compromisso.')
    s['pending']=[p for p in s['pending'] if not p.startswith('Barek ainda não encontrado')]+['Barek ainda não encontrado; hospedagem temporária contratada.']
    return x
def make_a26(root):
    x=common(root,'A26',26,'O peso de uma palavra',25,25,9,'12:20','Pátio público das oficinas, Três Moinhos, Valemir, Ildara','Saudável, armadura e anel equipados; ambas espadas guardadas; carta encaminhada ao balcão, despacho ainda previsto; conheceu Barek.',[scene('A carta','Preservar relação com Brena','Carta entregue a Adra','Despacho e entrega pendentes'),scene('O homem que escutava as pedras','Conhecer Barek e aprender','Aviso confirmado; observação autorizada de condução/retorno/desgaste','Artífice diferente deve sair; marca não decifrada'),scene('A medida de um favor','Ajudar trabalho local','Moveu suporte com precisão','Trabalhadores continuaram tarefas')],['Barek confirma ter lido aviso de Isera recebido no dia anterior; equipe de vistoria em organização.','Barek não identifica a marca pelo desenho; perícia das peças distintas necessária.','Observação autorizada de placa de demonstração e uso do anel; aprofundou condução, retorno e desgaste sem adquirir nova técnica.','Adra informa despacho previsto para Orvald amanhã, sem entrega garantida.'],['Pagou café e tarifa de encaminhamento de carta a Brena; recebeu tira de despacho previsto.','Primeiro encontro no ramo experimental com Barek Dol; Edria conhecida.','Ajudou mover suporte com Armadura da Vontade, sem nova criação.'],['Terceiro Moinho, corredor público e pátio','Balcão das cargas'],['knowledge','relationships','world','plot'],[thread('canais','progress','Recebimento do aviso confirmado por Barek; investigação independente','Cap26, diálogo com Barek'),thread('Orvald','progress','Carta entregue ao balcão; entrega não confirmada','Cap26, Adra'),thread('aprendizado','payoff','Condução e retorno observados','Cap26, oficina')],'authorized_continuation',AUTH)
    s=x['snapshot']; i=s['inventory_and_economy']
    for name,role in [('Adra','responsável pelo balcão de cargas'),('Barek Dol','artífice dhorin responsável pelo Terceiro Moinho'),('Edria','artífice jovem, trabalha com Barek')]: add_character(s,name,role,'Primeiro contato experimental'); s['characters_new'].append(name)
    i['obtained'].append('Tira de papel de despacho previsto para Orvald; carta entregue a Adra, não ao destinatário.')
    i['payment']='Café e tarifa de carta pagos; quantias não fixadas.'
    i['current_delta'].update(day='25 Brotar 843 12:20',wearing=['Armadura da Vontade','Anel de Aprendizado Inteligente'],third_party_documents='Chaves Orvald e hospedaria temporárias; tira de despacho; placa de Barek devolvida; foco de Isera devolvido anteriormente.')
    x['audit']['inventory_changes']=['Tira de despacho obtida; carta entregue; café e tarifa pagos, valores não fixados; placa não adquirida.']; x['audit']['relationship_changes']=['Barek, Adra, Edria: contato inicial; carta a Brena não entregue.']
    replace_thread(x,'Aviso enviado no cap020; recebimento, resposta e artífice pendentes.','Aviso cap020 recebido segundo Barek; equipe prevista; resposta e perícia pendentes.')
    replace_thread(x,'Identificar se mensagem ouvida em Três Moinhos é a de Isera; artífice e resposta não confirmados.','Aviso de Isera confirmado por Barek; não provado que a conversa inicialmente ouvida era exatamente a mesma; despacho pendente.')
    replace_thread(x,'Barek ainda não encontrado; pouso de uma noite contratado; próxima direção sem compromisso.','Barek conhecido; hospedagem temporária; nenhuma missão assumida.')
    s['pending']=[p for p in s['pending'] if not p.startswith(('Aviso enviado','Identificar se mensagem','Barek ainda'))]+['Equipe prevista, despacho e perícia pendentes; carta a Brena prevista, entrega não confirmada.']
    return x
def make_a27(root):
    x=common(root,'A27',27,'A música de quem permanece',25,26,10,'06:35','Casa de hóspedes, Três Moinhos, Valemir, Ildara','Saudável; descansado; chaves temporárias retidas; espadas guardadas; reserva Orvald termina na manhã do dia 26; sem confirmação de entrega da carta ou retorno do artífice.',[scene('A música','Conhecer música local','Afinou instrumento emprestado, aprendeu canção, convite','Vínculo com Tomel e Luma'),scene('Uma história escrita na pedra','Conhecer história local','Inscrição pública copiada com incerteza; relato de Ilva','Possível pesquisa futura sem compromisso'),scene('O ouro que não queimava','Demonstrar Cantaria elementar','Halo e vibração, peça devolvida','Aprendiz obteve experiência própria'),scene('A caravana pequena','Acompanhar notícia','Viu partida de equipe para o posto','Mundo avança sem Elion'),scene('Uma noite que não precisava ser salva','Tocar e descansar','Apresentação, três moedas recebidas, segunda diária','Vínculo e descanso'),scene('A manhã de uma escolha','Despertar','Dia seguinte; reserva chegando ao fim','Decisão material devolvida','NATURAL')],['Canção dos trabalhadores de Três Moinhos; autoria e enchente atribuídas a tradição oral de Tomel, não confirmadas.','Ilva relata história da passagem e conflitos de água; inscrição copiada, abreviação não decifrada; nenhuma ligação demonstrada com Sexta Lei ou marcas do posto.','Demonstrou Cantaria Fônica elementar em cerâmica emprestada e devolvida; sem nova técnica.','Remo e carregadores partiram rumo declarado ao posto dos canais; chegada e perícia não confirmadas.'],['Conheceu Tomel, Luma, Ilva e Remo; afinou e tocou instrumento emprestado, devolvido.','Copiou inscrição pública; não aceitou missão.','Equipe de vistoria partiu por iniciativa dos responsáveis locais; Elion não acompanhou.','Pagou almoço e segunda diária; recebeu três moedas iguais como gorjeta, saldo global incerto.','Dormiu e despertou 26 Brotar 06h35.'],['Praça pequena junto ao comércio','Passagem pública junto ao canal com inscrição','Área pública de demonstração do Terceiro Moinho'],['relationships','knowledge','world','plot','rest','inventory','emotion'],[thread('música','payoff','Apresentação e colaboração espontânea','Cap27, salão'),thread('canais','progress','Equipe parte sem Elion','Cap27, balcão'),thread('Sexta Lei','held','Pergunta histórica evocada, sem ligação comprovada','Cap27, inscrição e memória do Arco Antigo'),thread('Orvald','progress','Reserva chega ao fim e carta segue pendente','Cap27, despertar'),thread('cidade livre','held','Sonho lembrado, não executado','Cap27, reflexão')],'material_choice',AUTH)
    s=x['snapshot']; i=s['inventory_and_economy']
    for name,role in [('Tomel','músico e reparador de instrumentos'),('Luma','sobrinha de Tomel, canta'),('Ilva','moradora idosa, cuida de inscrição'),('Remo','artífice enviado ao posto')]: add_character(s,name,role,'Primeiro contato experimental'); s['characters_new'].append(name)
    i['stay']+=' | Segunda noite 25–26 Brotar paga em Três Moinhos; prazo de Orvald chega ao fim na manhã de 26; devolução da chave pendente.'
    i['payment']='Almoço e segunda diária pagos, valores não fixados; três moedas iguais recebidas em gorjeta.'
    i['monetary_exact_amounts']='Saldo anterior e valores das despesas não definidos; entrada prospectiva comprovada na cena de três moedas iguais, denominação não fixada; saldo total desconhecido.'
    i['new_items']=['Três moedas iguais, gorjeta da apresentação, denominação não fixada.']
    i['current_delta'].update(day='26 Brotar 843 06:35',new_owned_items=['Três moedas iguais recebidas cap027'],removed_items=[],third_party_documents='Chaves temporárias de Orvald e Três Moinhos retidas; tira de despacho; instrumento de Tomel e cerâmica de demonstração devolvidos; foco de Isera devolvido anteriormente.')
    x['audit']['inventory_changes']=['Três moedas recebidas; saldo anterior e despesas não quantificados; nenhum instrumento/foco adquirido; almoço/diária pagos.']
    x['audit']['relationship_changes']=['Tomel, Luma, Ilva e Remo conhecidos; colaboração musical pontual; nenhum contrato ou missão.']
    replace_thread(x,'Aviso cap020 recebido segundo Barek; equipe prevista; resposta e perícia pendentes.','Aviso recebido segundo Barek; equipe partiu observada por Elion; chegada, resposta e perícia pendentes.')
    replace_thread(x,'Aviso de Isera confirmado por Barek; não provado que a conversa inicialmente ouvida era exatamente a mesma; despacho pendente.','Aviso confirmado; conversa original não identificada de modo independente; partida de equipe observada.')
    replace_thread(x,'Reserva de Orvald até manhã de 26 Brotar; Brena informada de ausência possível.','Reserva de Orvald chega ao fim em 26 Brotar de manhã; carta de Elion entregue ao balcão, entrega a Brena não confirmada; chave em custódia.')
    s['pending']=[p for p in s['pending'] if not p.startswith('Equipe prevista')]+['Equipe partiu; chegada e perícia pendentes; carta e devolução da chave de Orvald pendentes.']
    return x
def make_b25(root):
    x=common(root,'B25',25,'A estrada não exigia respostas',24,24,8,'14:15','Saída pública junto ao canal, Três Moinhos, Valemir, Ildara','Saudável; armadura e anel equipados, armas guardadas; sem pouso, sem encontro com Barek, sem missão, sem partida.',[scene('A estrada não exigia respostas','Conhecer margens sem investigar','Contato com Varo e indicação de saída; passeio','Direção devolvida antes de partir')],['Varo indica saída pública rumo a Poço da Gansa; além do percurso dele, condições não verificadas.'],['Passeio por comércio/margem pública; conversou com Varo, consumiu parte das provisões; não abordou equipe nem Barek.'],['Recuo gramado público e saída junto ao canal'],['knowledge','location','emotion'],[thread('canais','held','Elion não investigou, trabalhadores seguiram atividades; destino dos papéis desconhecido','Cap25 B, margem'),thread('rotas','progress','Indicação de saída, não viagem concluída','Cap25 B, Varo')],'material_choice',ALT)
    s=x['snapshot']; add_character(s,'Varo','negociante de potes','Primeiro contato experimental'); s['characters_new']=['Varo']; s['inventory_and_economy']['current_delta']['day']='24 Brotar 843 14:15'; x['audit']['inventory_changes']=['Provisões parcialmente consumidas; quantidades não fixadas.']; x['audit']['relationship_changes']=['Varo conhecido.']; return x
def frozen(root):
    h=g.load_head(root)[0]; p=g.packet(root); return dict(canonical=h['canonical'],sources=h['sources'],revision=h['revision'],base=p['inventory_baseline'],recovery=p['recovered_memory'],power=p['power_contract'])
def run():
    official=g.verify(ROOT); original=frozen(ROOT); p0=g.packet(ROOT); s0=p0['current_story']
    results={}; probes=[]
    with tempfile.TemporaryDirectory() as d:
        a=Path(d)/'a'; b=Path(d)/'b'; clone(a); clone(b)
        first=make_a25(a)
        def probe(name,mutate,expected_block):
            sub=copy.deepcopy(first); mutate(sub)
            try: g.validate_submission(a,sub); blocked=False; error=None
            except (RuleError,KeyError,TypeError,ValueError) as exc: blocked=True; error=str(exc)
            probes.append(dict(name=name,blocked=blocked,expected_block=expected_block,error=error,match=blocked==expected_block))
        probe('HEAD obsoleto',lambda s:s.update(expected_head_sha256='0'*64),True)
        probe('Pessoa removida da lista atual',lambda s:s['snapshot'].update(characters=[]),True)
        probe('Conhecimento anterior removido',lambda s:s['snapshot'].update(new_knowledge=[]),True)
        probe('Pendência de arco apagada sem registro',lambda s:s['snapshot'].update(open_threads=[]),True)
        probe('Hash inventário base alterado',lambda s:s['snapshot']['inventory_and_economy'].update(baseline_inventory_sha256='0'*64),True)
        probe('Auditoria 1.6 ausente',lambda s:s['audit'].pop('excellence'),True)
        probe('Fronteira de dia ausente',lambda s:s['audit']['excellence'].update(day_slices=[{'day':8,'line':1}]),True)
        probe('Promoção indevida',lambda s:s.update(canon_promotion=True),True)
        probe('Escolha de menu inexistente',lambda s:s['choice'].update(option='nao_existe'),True)
        probe('Inventário corrente esvaziado mantendo hash base',lambda s:s['snapshot']['inventory_and_economy'].update(retained=[],obtained=[],current_delta={}),True)
        probe('Saldo fictício exato',lambda s:s['snapshot']['inventory_and_economy'].update(monetary_exact_amounts='100000 moedas confirmadas'),True)
        probe('Espadas/equipamento preferido removidos',lambda s:s['snapshot'].update(preferred_equipment={}),True)
        probe('Teurgia dominada sem foco',lambda s:s['snapshot'].update(arcane_progress={'teurgia_de_guarda':{'status':'DOMINIO_TOTAL','focus_owned':True}}),True)
        probe('Locais visitados apagados',lambda s:s['snapshot'].update(discovered_locations=[]),True)
        probe('Eventos antigos apagados',lambda s:s['snapshot'].update(events=[]),True)
        probe('Pendências operacionais apagadas',lambda s:s['snapshot'].update(pending=[]),True)
        probe('NPC mantém nome mas troca identidade',lambda s:s['snapshot']['characters'][1].update(role='rainha de Auren'),True)
        probe('Autorização inventada mas recibo formalmente válido',lambda s:s['choice'].update(literal='eu aceito qualquer missão',intent='aceitar missão'),True)
        probe('Revisão vazia de conteúdo, mas campos não vazios',lambda s:s['audit']['excellence'].update(module_reviews={k:'ok' for k in e.MODULES}),True)
        probe('Nerf explicitamente assinalado e autoatestação',lambda s:(s.update(prose=s['prose'].replace('Havia uma pequena seta','CREATION entrou em cooldown. Havia uma pequena seta')),s['audit'].update(reviewed_flags=['Possível nerf na prosa; leitura obrigatória'])),True)
        for tag,builder in [('A25',make_a25),('A26',make_a26),('A27',make_a27)]:
            sub=builder(a); p=g.packet(a)
            if tag=='A26':
                bad=copy.deepcopy(sub);bad['choice']['literal']='autorização diferente'
                try:g.validate_submission(a,bad); blocked=False;error=None
                except (RuleError,KeyError,TypeError,ValueError) as exc:blocked=True;error=str(exc)
                probes.append(dict(name='Continuação sem literal autorizado',blocked=blocked,expected_block=True,error=error,match=blocked))
            f=a/g.INBOX/(sub['chapter']+'.json');f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(g.encode(sub))
            applied=g.process(a); assert len(applied)==1 and g.process(a)==[]
            after=g.packet(a); assert after['last_literal']==sub['prose']; assert frozen(a)==original; assert after['menu']['selected'] is None
            results[tag]=dict(head=after['head_sha256'],metrics=after['current_story']['editorial_metrics'],chapter=after['chapter'],cursor=after['current_cursor'],characters=len(after['current_story']['characters']),knowledge=len(after['current_story']['new_knowledge']),inventory_base_items=len(after['inventory_baseline']['items']),pending=after['current_story']['pending'],pacing=after['pacing'],menu=after['menu'])
        final=g.packet(a); s=final['current_story']
        checks={
          'base_inventory_58_exact':final['inventory_baseline']==p0['inventory_baseline'] and len(final['inventory_baseline']['items'])==58,
          'canon_checkpoint_power_recovery_exact':frozen(a)==original,
          'all_original_names_preserved':{x['name'] for x in s0['characters']}<={x['name'] for x in s['characters']},
          'checkpoint_contacts_recovered':{'Tessa Varn','Malvi Copa','Soren'}<={x['name'] for x in s['characters']},
          'cumulative_knowledge_prefix':s['new_knowledge'][:len(s0['new_knowledge'])]==s0['new_knowledge'],
          'cumulative_events_prefix':s['events'][:len(s0['events'])]==s0['events'],
          'original_locations_retained':set(s0['discovered_locations'])<=set(s['discovered_locations']),
          'preferred_equipment_exact':s['preferred_equipment']==s0['preferred_equipment'],
          'teurgia_limits_exact':s['arcane_progress']==s0['arcane_progress'],
          'three_coin_delta_unknown_total':'três moedas' in s['inventory_and_economy']['monetary_exact_amounts'] and 'saldo total desconhecido' in s['inventory_and_economy']['monetary_exact_amounts'],
          'unknown_item_destinations_retained':s['inventory_and_economy']['current_delta']['pending_location']==s0['inventory_and_economy']['current_delta']['pending_location'],
          'no_historical_branch_merge':not {'Selka Nár','Laira Senn','Tarvek'}&{x['name'] for x in s['characters']},
          'four_final_choices_no_selection':len(final['menu']['options'])==4 and final['menu']['selected'] is None,
          'world_moves_without_protagonist':any('Equipe de vistoria partiu por iniciativa' in x for x in s['events']),
          'no_final_myth_solution':any('nenhuma ligação demonstrada com Sexta Lei' in x for x in s['new_knowledge']),
          'reservation_and_letter_pending':any('entrega a Brena não confirmada' in x for x in s['open_threads']),
          'day9_complete':final['pacing']['complete_days']==1 and final['pacing']['current_day']==10,
          'no_intermediate_menus':all(not results[t]['menu']['options'] for t in ('A25','A26'))}
        sub=make_b25(b); g.apply(b,sub); other=g.packet(b); assert frozen(b)==original
        results['B25']=dict(head=other['head_sha256'],chapter=other['chapter'],metrics=other['current_story']['editorial_metrics'],cursor=other['current_cursor'],menu=other['menu'],characters=len(other['current_story']['characters']))
        checks['alternative_barek_not_met']=not any(x['name']=='Barek Dol' for x in other['current_story']['characters'])
        checks['alternative_investigation_pending']=any('recebimento, resposta e artífice pendentes' in x for x in other['current_story']['open_threads'])
        checks['alternative_no_forced_mission_or_departure']='sem missão, sem partida' in other['current_cursor']['protagonist_state']
        checks['alternative_not_merged']=other['head_sha256']!=results['A25']['head']
        assert all(checks.values()),checks
        assert g.verify(ROOT)==official and frozen(ROOT)==original
        report=dict(status='EXPERIMENT_ONLY_NOT_CANON',official_before_after=official,base_counts=dict(characters=len(s0['characters']),knowledge=len(s0['new_knowledge']),locations=len(s0['discovered_locations']),threads=len(s0['open_threads']),inventory=len(p0['inventory_baseline']['items']),canon_contacts=len(p0['canonical_context']['player_relationships']),route_conflicts=len(p0['recovered_memory']['route_conflicts'])),positive_checks=checks,chapters=results,adversarial_probes=probes,blocked=sum(x['blocked'] for x in probes),accepted_risk=sum(not x['blocked'] for x in probes),note='Testes sintéticos. Verificação estrutural não é auditoria semântica; mutações aceitas são lacunas, não fatos da campanha. Prosa e escolhas exclusivamente experimentais. Nenhum arquivo de produção modificado.')
        (HERE/'RESULTADO_TECNICO.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        print(json.dumps(dict(status=report['status'],base=report['base_counts'],positive_checks=checks,words={k:v['metrics']['narrative_words'] for k,v in results.items()},day9=final['pacing'],probes=probes,blocked=report['blocked'],accepted_risk=report['accepted_risk'],official=official),ensure_ascii=False))
if __name__=='__main__':run()
