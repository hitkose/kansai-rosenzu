"""手順2: 駅データ.jp の CSV から関西の2府4県の駅・路線・接続を抽出し、geo.json の線形を付けて build/data.json に出力する"""
import re,json,collections
from common import act,ln,co,edges,area,gkey
lines=sorted(edges)
# ラインカラー。駅データ.jp に色があるのは東京メトロだけなので、他は公式の色に近い値を手で入れている（要確認）
# 2026-12-03: 一部の色を日本語版 Wikipedia「日本の鉄道ラインカラー一覧」の記載値に直した（路線自身の色と判断できたものだけ）
# 関西版（2026-12-07）: 東海版・中国地方版にもある路線はその色。大阪メトロ・大阪モノレール・阪堺・神戸の各線などは駅データ.jp の色。
# JR西日本の路線記号の色・阪急・阪神・京阪・近鉄・南海の路線ごとの色は記憶にもとづく近い値か、隣り合う路線を見分けやすい仮の色（要確認）
COL={
'11503':'#F68B1E','11509':'#00A54F','11510':'#E8B000','11511':'#73B839','11609':'#0072BC','11616':'#2E8B57','11631':'#E46D1F','11634':'#8F5A2B',
'11415':'#2E6FB5','11422':'#3B9C9C','11601':'#0072BC','11602':'#0072BC','11603':'#0072BC','11608':'#0072BC','11613':'#5E5CB8',
'11605':'#00B2E5','11607':'#00A54F','11614':'#8E3C8F','11615':'#2E8B57','11617':'#DD006D','11618':'#A0743A','11622':'#C47A2C',
'11623':'#F0503C','11624':'#1E3E8A','11625':'#DD006D','11626':'#F18C1F','11627':'#F18C1F','11628':'#1E3E8A','11629':'#F7B200',
'11630':'#F7B200','11632':'#6F8F3A','11633':'#8F5A2B','11635':'#B5462F','11636':'#E95295','11637':'#B6315C','11639':'#00A0E9',
'11640':'#00A0E9','11641':'#7E8C8F',
'31001':'#E60012','31020':'#E60012','31002':'#F39800','31003':'#D7000F','31005':'#C8102E','31007':'#9B59B6','31011':'#E95295',
'31012':'#B5462F','31016':'#00A650','31017':'#3B9C9C','31018':'#C47A2C','31021':'#8F5A2B','31022':'#2BA6A0','31023':'#72BC4A',
'31024':'#7B3F98','31025':'#F08300','31026':'#7B3F98',
'32001':'#0B6FB8','32002':'#5E5CB8','32003':'#2E5FA8','32004':'#00A0E9','32005':'#E4007F','32006':'#2BA6A0','32007':'#E46D1F',
'32008':'#8F5A2B','32009':'#72BC4A','99616':'#00A650',
'33001':'#0D3C8C','33008':'#0D3C8C','33004':'#0D3C8C','33002':'#00A0E9','33003':'#2BA6A0','33005':'#7B3F98','33006':'#72BC4A','33007':'#E46D1F',
'34001':'#0068B6','34002':'#E4007F','34003':'#00A650','34004':'#2BA6A0','34005':'#9B59B6','34006':'#F39800','34007':'#8F5A2B',
'34008':'#72BC4A','34009':'#C47A2C',
'35001':'#004EA2','35002':'#E6007F','35003':'#00A0E9',
'99601':'#00A0E9','99602':'#E95295','99603':'#F39800','99604':'#8F5A2B','99605':'#B5462F','99606':'#C8102E','99607':'#00A650',
'99608':'#E46D1F','99609':'#2E5FA8','99653':'#2BA6A0','99610':'#00A650','99611':'#E60012','99612':'#7B3F98','99613':'#E95295',
'99614':'#E5171F','99615':'#B72142','99617':'#2E5FA8'}
# 路線名の「(東京～熱海)」のような区間の注記は外す。外すと他の路線と同じ名前になる場合（八高線など）は残す
_short=lambda l:re.sub(r'\([^)]*～[^)]*\)','',ln[l]['line_name'])
_cnt=collections.Counter(_short(l) for l in edges)
def lname(l):
  n=_short(l)
  return n if _cnt[n]==1 else ln[l]['line_name']
used=set()
for l in lines:
  for a,b in edges[l]: used.add(a);used.add(b)
# 乗換駅のまとめ方: 駅データ.jp のグループコードが同じでも、駅名が違えば別の駅として扱う（common.gkey）
# （例: 御茶ノ水と新御茶ノ水、京成関屋と牛田）。〈〉内の副名と「ヶ/ケ」の表記ゆれは同じ名前とみなす
gm=collections.defaultdict(list)
for c in used: gm[gkey(c)].append(c)
gkeys=sorted(gm,key=lambda k:(int(k.split('|')[0]),min(int(c) for c in gm[k])))
gidx={g:i for i,g in enumerate(gkeys)}
# 駅の位置は、線路上の位置（geom.py の build/anchor.json）があればそれを使う。なければ駅データ.jp の座標
ANC=json.load(open('build/anchor.json',encoding='utf-8'))
pos=lambda c:ANC.get(c) or [float(act[c]['lat']),float(act[c]['lon'])]
G=[]
for g in gkeys:
  mem=sorted(gm[g]);nm=collections.Counter(act[c]['station_name'] for c in mem)
  s0=act[min(mem,key=lambda c:(-nm[act[c]['station_name']],len(act[c]['station_name']),int(c)))]  # 最も多い表記、同数なら短い表記
  ws=[area(act[c]) for c in mem];w=next((x for x in ws if x),'')
  G.append({'n':s0['station_name'],'w':w,'la':round(sum(pos(c)[0] for c in mem)/len(mem),5),'lo':round(sum(pos(c)[1] for c in mem)/len(mem),5),'l':[],'o':0 if w else 1})
L=[]
GEO=json.load(open('build/geo.json',encoding='utf-8'))
for li,l in enumerate(lines):
  cs=sorted({c for e in edges[l] for c in e},key=lambda c:(int(act[c]['e_sort'] or c),int(c)))
  ix={c:i for i,c in enumerate(cs)}
  L.append({'n':lname(l),'c':('#'+ln[l]['line_color_c']) if ln[l]['line_color_c'] else COL.get(l,'#888888'),'co':co[ln[l]['company_cd']]['company_name'],
    's':[[gidx[gkey(c)],round(pos(c)[0],5),round(pos(c)[1],5)] for c in cs],'e':[[ix[a],ix[b]] for a,b in edges[l]],'g':[[v for p in GEO[f'{l}|{a}|{b}'] for v in p] if f'{l}|{a}|{b}' in GEO else 0 for a,b in edges[l]]})
  for c in cs:
    gl=G[gidx[gkey(c)]]['l']
    if li not in gl: gl.append(li)
d={'L':L,'G':G}
s=json.dumps(d,ensure_ascii=False,separators=(',',':'))
open('build/data.json','w',encoding='utf-8').write(s)
print(len(G),sum(1-g['o'] for g in G),len(s))
