from pathlib import Path
import re, subprocess, tempfile, gzip, hashlib
from html.parser import HTMLParser
root=Path(__file__).resolve().parents[1]
html=(root/'dashboard_source.html').read_text(encoding='utf8')
class DOM(HTMLParser):
 def __init__(self): super().__init__(); self.ids=[]
 def handle_starttag(self,tag,attrs):
  for key,value in attrs:
   if key=='id':self.ids.append(value)
d=DOM();d.feed(html)
assert len(d.ids)==len(set(d.ids)), 'Duplicate DOM IDs'
for n in range(1,4):
 for key in [f'homeCan{n}Name',f'can{n}Badge',f'can{n}Traffic',f'can{n}Age']:assert key in d.ids,key
assert 'data-topology=' not in html
assert "pendingTopology=pendingProfile===1?1:2" in html
assert "canABadge" not in html and "canBBadge" not in html
scripts=re.findall(r'<script[^>]*>(.*?)</script>',html,re.S)
with tempfile.TemporaryDirectory() as temp:
 for n,script in enumerate(scripts):
  path=Path(temp)/f'script{n}.js';path.write_text(script,encoding='utf8')
  subprocess.run(['node','--check',str(path)],check=True)
embedded=(root/'index_html.h').read_text(encoding='utf8')
assert gzip.decompress(bytes(int(x,16) for x in re.findall(r'0x([0-9a-fA-F]{2})',embedded)))==(root/'dashboard_source.html').read_bytes()
for p in list(root.glob('*.h'))+list(root.glob('*.ino'))+list(root.glob('*.md')):
 text=p.read_text(encoding='utf-8-sig')
 assert not re.search(r'\bMCP2515\b|\bSPI\b',text,re.I),p.name
 # Attribution and the external APK link legitimately name the upstream project.
 if p.name=='dcas_settings.h':
  credit='// Adapted from t2can-universal-unlock PR #33. No periodic replay.'
  text='\n'.join(line for line in text.splitlines() if line.strip()!=credit)
 elif p.name=='README.md':
  text=text.replace('https://github.com/06066060606060/t2can-universal-unlock/releases/tag/android_1.2.1', '', 1)
 assert not re.search(r't-?2-?can',text,re.I),p.name
 assert not re.search(r'\btwai_(?:transmit|receive|driver_install|driver_uninstall|start|stop)\(',text),p.name
print(f'PASS: {len(scripts)} JavaScript scripts parsed, physical DOM IDs, fixed profile selection, gzip/source identity, native API and removed transport scan')

# Removed menus and APIs must not survive in the shipped dashboard.
for retired in ('panelLabR79','panelLabSummonHeartbeat','panelLabAutoLaneChange','panelLabDriverWindow','panelLabDriverMonitor','bannedCarToggle','tlsscRestoreToggle'):
 assert retired not in d.ids, retired
assert 'data-panel="panelR79"' in html
# Settings retain their original navigation and inline root controls.
def settings_markup(source):
 return re.search(r'<main\b[^>]*data-page="settings"[^>]*>(.*?)</main>',source,re.S).group(1)
settings=settings_markup(html)
assert not re.search(r'class="[^"]*\b(?:settingsCategory|categoryReveal|settingsItem)\b',settings), 'Settings rows must retain the original visible layout'
reference=(root/'tests/fixtures/settings_v3390_reference.html').read_text(encoding='utf8')
assert hashlib.sha256(reference.encode()).hexdigest()=='5ec8efc261a97f983e0434ebde2b05ce5d716fbd1647484883c60d7e554e1577','Unexpected change to the v3.39.0 fixture'
expected_settings=settings_markup(reference)
expected_panels=re.findall(r'data-panel="([^"]+)"',expected_settings)
assert len(set(expected_panels))==len(expected_panels)==25
for path in (root/'dashboard_source.html', root/'zh-CN/dashboard_source.zh-CN.html', root/'zh-TW/dashboard_source.zh-TW.html'):
 markup=path.read_text(encoding='utf8')
 assert re.findall(r'data-panel="([^"]+)"',settings_markup(markup))==expected_panels, f'{path.name}: Settings navigation order'
 for panel in expected_panels:
  assert markup.count(f'id="{panel}"')==1, f'{path.name}: missing or duplicate {panel}'
assert re.findall(r'class="sectiontitle">([^<]+)</div>',settings)==['Features','Experimental','System'], 'Original static section headings'
assert '<details' not in settings and '<button type="button" class="categorySummary' not in settings
for action in ('rebootRow','resetSettingsBtn','resetNvsKeepBleBtn','factoryResetBtn'):
 assert re.search(r'<div\b(?=[^>]*class="listrow clickable")(?=[^>]*id="'+action+r'")[^>]*>',settings), action+' remains a direct action row'
diag=html.split('<section class="panel" id="panelDiag">',1)[1].split('<section class="panel"',1)[0]
diag_sections=['system','memory','wireless','ble','can1','can2','can3','recovery']
assert re.findall(r'data-diag-category="([^"]+)"',diag)==diag_sections, 'Diagnostics must expand eight inline categories in the same screen'
assert 'data-panel=' not in diag, 'Diagnostics categories must not navigate to detail/subview panels'
assert '<details' not in diag
assert re.findall(r'data-diag-section="([^"]+)"',diag)==diag_sections, 'Each category has one inline diagnostic region'
assert 'data-diag-view=' not in html, 'CAN Status/Traffic/Errors/Recovery must share the selected bus region'
for key in diag_sections:
 suffix=key.capitalize()
 assert re.search(r'<button\b(?=[^>]*id="diagToggle'+suffix+r'")(?=[^>]*data-diag-toggle="'+key+r'")(?=[^>]*aria-controls="diagBody'+suffix+r'")(?=[^>]*aria-expanded="false")[^>]*>',diag), key+' must begin collapsed with a native accessible toggle'
 assert re.search(r'<div\b(?=[^>]*id="diagBody'+suffix+r'")(?=[^>]*data-diag-section="'+key+r'")(?=[^>]*role="region")(?=[^>]*aria-labelledby="diagToggle'+suffix+r'")(?=[^>]*\binert(?:\s|=|>))[^>]*>',diag),key+' closed content must be labelled and inert'
for old in ('panelDiagSystem','panelDiagMemory','panelDiagWireless','panelDiagBle','panelDiagRecovery'):
 assert old not in d.ids,old+' must be inline content, not another panel'
for n in range(1,4):
 for suffix in ('','Status','Traffic','Errors','Recovery'):
  assert f'panelDiagCan{n}{suffix}' not in d.ids,'CAN subview navigation must be removed'
 for suffix in ('State','Pins','Mode','Init','TrafficState','Rx','Polls','Queues','Tx','ErrorsState','Errors','DriverErrors','Loss','RecoveryState','BusOff','Recovery'):
  assert f'diagCan{n}{suffix}' in d.ids,'Selected CAN accordion must preserve '+suffix+' information'
for action in ('btnResetStats','btnReinit'):
 assert html.count('id="'+action+'"')==1,action+' must have one persistent Diagnostics action'
 assert re.search(r'id="diagActionsCard"[\s\S]*id="'+action+'"',diag),action+' must remain outside accordion content'
for download in ('diagSystemStatsJson','diagBleCsvSystem','diagBleCsv'):
 assert download in d.ids,download+' must remain available'
assert 'href="/api/system/boot-capture.csv"' in diag
# Frozen BUS OFF evidence uses the existing managed-download path so exports
# own the busy indicator and suspend dashboard polling until they finish.
recovery_downloads=diag.split('id="diagBodyRecovery"',1)[1].split('id="diagActionsCard"',1)[0]
recovery_grid=re.search(r'<div class="diagButtons">(.*?)</div>',recovery_downloads,re.S).group(1)
for route in ('A','B'):
 button=f'diagCan{route}TxCsv'
 assert button in d.ids,button+' must expose the existing TX trace export'
 assert re.search(r'<button class="btn linkbtn" id="'+button+r'">Route '+route+r' TX CSV</button>',recovery_grid),button+' must reuse Logs & Recovery download controls with an honest unloaded-profile label'
 assert re.search(r"\$\('"+button+r"'\)\.onclick=\(\)=>downloadFile\('/api/system/can"+route.lower()+r"-tx\.csv','P4-CAN_CAN"+route+r"_TX_TRACE\.csv','[^']+'\)",html),button+' must use the existing managed download helper and unchanged endpoint/filename'
assert '<button class="btn linkbtn" id="diagCanErrorsJson">CAN Error JSON</button>' in recovery_grid, 'CAN Error JSON must reuse the existing recovery controls'
assert "$('diagCanErrorsJson').onclick=()=>downloadFile('/api/system/can-errors.json','P4-CAN_CAN_ERRORS.json','Preparing CAN Error JSON')" in html, 'CAN Error JSON must pause polling through the managed helper'
assert 'function setCategoryOpen' not in html and 'setupSettingsAccordions' not in html
assert 'function setupSettingsPanels' in html and 'setupSettingsPanels();' in html
for retired in ('activeProfileCan','activeProfileTurn','activeProfileCaps'):
 assert retired not in d.ids,retired
for key in ('preheatToggle','preheatTargetC','preheatRaw','thermalFold','thPipes','thFlowPtLine','thFlowBatLine','batteryPreheatSettingsRow'):
 assert key in d.ids,key
assert 'id="homeCanCard"' in html and 'id="homeCanDetails"' in html
assert not re.search('[\uac00-\ud7a3]',html),'Dashboard labels must remain English'
for region in ('homeCanDetails','panelCanGpio','panelDiag'):
 area=html.split('id="'+region+'"',1)[1].split('</details>' if region=='homeCanDetails' else '<section class="panel"',1)[0]
 for n in range(1,4):assert 'data-can-role="'+str(n)+'"' in area,region+' must label every physical bus for the active profile'
setup=html.split('id="topologyStep"',1)[1].split('id="highlandTurnStep"',1)[0]
assert not re.search(r'TX\d|RX\d',setup),'Setup must not present fixed defaults as current wiring'
assert 'saved CAN GPIO mapping or firmware defaults' in setup and 'Check active pins' in setup
assert 'r79TimingWarnings' in d.ids
# Compare parsed markup, ignoring formatting whitespace and attribute order.
class SettingsDOM(HTMLParser):
 def __init__(self): super().__init__(); self.root={'tag':'root','attrs':{},'children':[]}; self.stack=[self.root]
 def handle_starttag(self,tag,attrs):
  node={'tag':tag,'attrs':dict(attrs),'children':[]}; self.stack[-1]['children'].append(node)
  if tag not in ('area','base','br','col','embed','hr','img','input','link','meta','param','source','track','wbr'): self.stack.append(node)
 def handle_startendtag(self,tag,attrs): self.handle_starttag(tag,attrs)
 def handle_endtag(self,tag):
  for i in range(len(self.stack)-1,0,-1):
   if self.stack[i]['tag']==tag: self.stack=self.stack[:i]; break
 def handle_data(self,text):
  text=' '.join(text.split())
  if text:self.stack[-1]['children'].append(text)
def descendants(node):
 yield node
 for child in node['children']:
  if isinstance(child,dict):yield from descendants(child)
def parse(markup):
 parser=SettingsDOM()
 parser.feed(markup)
 return parser.root
settings_dom=parse(settings)
assert settings_dom==parse(expected_settings),'Settings rows, descriptions, inline controls or reset styles changed from v3.39.0'
for retired in ('panelIsaSuppression','panelDriverMonitoring','panelAppearance','panelRefresh','panelMenu','panelActionsMenu'):
 assert retired not in d.ids,retired+' must be an inline Settings control, not a new detail page'
nodes=list(descendants(settings_dom))
assert 'actionsMenuToggle' not in d.ids and 'actionsNavBtn' not in d.ids
assert settings.index('id="serviceModeSettingsCard"')>settings.index('id="factoryResetBtn"')
assert 'id="panelBatteryPreheat"' in html
for control in ('isaSuppressionToggle','driverMonitoringToggle','s3xyFeatureToggle','dashboardThemeMode','dashboardPollRate','sysFw'):
 assert any(n['attrs'].get('id')==control for n in nodes),control+' must be in Settings root'
print('PASS: v3.39.0 Settings structure, inline controls and all 25 menu targets in three languages')

# Check the actual header elements, including panels with no subtitle.
def detail_headers(root):
 headers={}
 for node in descendants(root):
  if node['attrs'].get('id') not in detail_ids:continue
  assert 'panel' in node['attrs'].get('class','').split(), node['attrs']['id']
  content=next(child for child in node['children'] if isinstance(child,dict) and 'panelin' in child['attrs'].get('class','').split())
  # The later R79 AP CONTROL subtitle belongs to the panel body.
  headers[node['attrs']['id']]=[child for child in content['children'] if isinstance(child,dict) and
      set(child['attrs'].get('class','').split()) & {'paneltop','panelHero','panelSub'}][:3]
 return headers
detail_ids=set(expected_panels)|{'panelNagModeH'}
full_dom=parse(html)
expected_headers=detail_headers(parse(reference))
actual_headers=detail_headers(full_dom)
assert set(expected_headers)==set(actual_headers)==detail_ids
for panel,heading in expected_headers.items():
 assert len(heading)>=2 and actual_headers[panel]==heading, f'{panel}: detail heading changed from v3.39.0'
print(f'PASS: {len(expected_headers)} Settings detail headers and subtitles')

# Fields and side effects belong to their inline region, not a hidden old panel.
all_nodes=list(descendants(full_dom))
for n in range(1,4):
 region=next(node for node in all_nodes if node['attrs'].get('id')==f'diagBodyCan{n}')
 ids={node['attrs'].get('id') for node in descendants(region)}
 for suffix in ('State','Pins','Mode','Init','TrafficState','Rx','Polls','Queues','Tx','ErrorsState','Errors','DriverErrors','Loss','RecoveryState','BusOff','Recovery'):
  assert f'diagCan{n}{suffix}' in ids,f'CAN {n} must show every metric inside its one accordion'
 labels=[node['children'] for node in descendants(region) if node['attrs'].get('class')=='detailSectionLabel']
 assert labels==[['STATUS'],['TRAFFIC'],['ERRORS'],['RECOVERY']],f'CAN {n} retains four static information groups'
actions=next(node for node in all_nodes if node['attrs'].get('id')=='diagActionsCard')
assert {node['attrs'].get('id') for node in descendants(actions)} >= {'btnResetStats','btnReinit'}
for node in all_nodes:
 if node['attrs'].get('data-diag-section'):
  ids={child['attrs'].get('id') for child in descendants(node)}
  assert not ids&{'btnResetStats','btnReinit'},'Single actions must remain outside expandable content'
print('PASS: eight accessible inline Diagnostics regions, complete CAN groups, persistent single actions and original downloads')
