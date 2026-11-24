"""Calendar, durations and explicit transport; no real-time clock."""
from .core import require,integer
from math import ceil,isfinite
MONTHS=('Brotar','Céu-Claro','Florália','Solmaior','Marés-Altas','Dourafogo','Vindima','Cobre','Ventosul','Névoas','Noite-Longa','Geada','Véu')
WEEK=('Luar','Alva','Brasa','Vento','Raiz','Maré','Repouso')
DAY=1440

def encode(year,month,day,hour=0,minute=0):
    require(type(year) is int and month in MONTHS,'Data inválida')
    m=MONTHS.index(month); require(type(day) is int and 1<=day<=(5 if m==12 else 30),'Dia inválido')
    require(type(hour) is int and 0<=hour<24 and type(minute) is int and 0<=minute<60,'Hora inválida')
    return (year*365+m*30+day-1)*DAY+hour*60+minute

def decode(t):
    require(type(t) is int,'Minuto inválido'); d,minute=divmod(t,DAY); y,day=divmod(d,365); m,day=divmod(day,30)
    return {'year':y,'month':MONTHS[m],'day':day+1,'time':f'{minute//60:02d}:{minute%60:02d}','weekday':WEEK[(d-843*365)%7]}

def route_minutes(route, means):
    # Route-specific evidence and speeds, not global guesses.
    require(means in route['speeds'],'Meio de transporte sem prova')
    km=route['km']; speed=route['speeds'][means]
    require(type(km) in (int,float) and type(speed) in (int,float) and isfinite(km) and isfinite(speed) and km>0 and speed>0,'Métrica inválida')
    return ceil(km/speed*60)
