"""Build an HWPX (Hangul OWPML) file from content.json using only the standard library."""
import json, sys, zipfile
from xml.sax.saxutils import escape

content = json.load(open(sys.argv[1], encoding='utf-8'))
OUT = sys.argv[2]
FONT = '맑은 고딕'
TEXT_W = 59528 - 5669 * 2  # A4 width minus 2 cm margins (HWPUNIT)
TABLE_W = TEXT_W - 600
HEAD_FILL = '#E7EEF7'

NS = ('xmlns:ha="http://www.hancom.co.kr/hwpml/2011/app" xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph" '
      'xmlns:hp10="http://www.hancom.co.kr/hwpml/2016/paragraph" xmlns:hs="http://www.hancom.co.kr/hwpml/2011/section" '
      'xmlns:hc="http://www.hancom.co.kr/hwpml/2011/core" xmlns:hh="http://www.hancom.co.kr/hwpml/2011/head" '
      'xmlns:hhs="http://www.hancom.co.kr/hwpml/2011/history" xmlns:hm="http://www.hancom.co.kr/hwpml/2011/master-page" '
      'xmlns:hpf="http://www.hancom.co.kr/schema/2011/hpf" xmlns:dc="http://purl.org/dc/elements/1.1/" '
      'xmlns:opf="http://www.idpf.org/2007/opf/" xmlns:ooxmlchart="http://www.hancom.co.kr/hwpml/2016/ooxmlchart" '
      'xmlns:hwpunitchar="http://www.hancom.co.kr/hwpml/2016/HwpUnitChar" xmlns:epub="http://www.idpf.org/2007/ops" '
      'xmlns:config="urn:oasis:names:tc:opendocument:xmlns:config:1.0"')
XMLDECL = '<?xml version="1.0" encoding="UTF-8" standalone="yes" ?>'

# ---------- registries for char / para properties ----------
char_props, para_props = [], []

def char_id(size=10.5, bold=False, color='#000000'):
    key = (int(size * 100), bold, color)
    if key not in char_props:
        char_props.append(key)
    return char_props.index(key)

def para_id(align='JUSTIFY', prev=0, nxt=0, left=0, indent=0, line=160, keep_next=False):
    key = (align, prev, nxt, left, indent, line, keep_next)
    if key not in para_props:
        para_props.append(key)
    return para_props.index(key)

# property 0 of each must be the "바탕글" defaults
char_id()
para_id()

def char_pr_xml(i, key):
    h, bold, color = key
    langs = 'hangul="{0}" latin="{0}" hanja="{0}" japanese="{0}" other="{0}" symbol="{0}" user="{0}"'
    return (f'<hh:charPr id="{i}" height="{h}" textColor="{color}" shadeColor="none" useFontSpace="0" useKerning="0" '
            f'symMark="NONE" borderFillIDRef="2">'
            f'<hh:fontRef {langs.format(0)}/><hh:ratio {langs.format(100)}/><hh:spacing {langs.format(0)}/>'
            f'<hh:relSz {langs.format(100)}/><hh:offset {langs.format(0)}/>'
            + ('<hh:bold/>' if bold else '') +
            '<hh:underline type="NONE" shape="SOLID" color="#000000"/><hh:strikeout shape="NONE" color="#000000"/>'
            '<hh:outline type="NONE"/><hh:shadow type="NONE" color="#C0C0C0" offsetX="10" offsetY="10"/></hh:charPr>')

def para_pr_xml(i, key):
    align, prev, nxt, left, indent, line, keep_next = key
    margin = (f'<hh:margin><hc:intent value="{indent}" unit="HWPUNIT"/><hc:left value="{left}" unit="HWPUNIT"/>'
              f'<hc:right value="0" unit="HWPUNIT"/><hc:prev value="{prev}" unit="HWPUNIT"/>'
              f'<hc:next value="{nxt}" unit="HWPUNIT"/></hh:margin>'
              f'<hh:lineSpacing type="PERCENT" value="{line}" unit="HWPUNIT"/>')
    return (f'<hh:paraPr id="{i}" tabPrIDRef="0" condense="0" fontLineHeight="0" snapToGrid="1" suppressLineNumbers="0" checked="0">'
            f'<hh:align horizontal="{align}" vertical="BASELINE"/><hh:heading type="NONE" idRef="0" level="0"/>'
            f'<hh:breakSetting breakLatinWord="KEEP_WORD" breakNonLatinWord="KEEP_WORD" widowOrphan="0" '
            f'keepWithNext="{1 if keep_next else 0}" keepLines="0" pageBreakBefore="0" lineWrap="BREAK"/>'
            f'<hh:autoSpacing eAsianEng="0" eAsianNum="0"/>'
            f'<hp:switch><hp:case hp:required-namespace="http://www.hancom.co.kr/hwpml/2016/HwpUnitChar">{margin}</hp:case>'
            f'<hp:default>{margin}</hp:default></hp:switch>'
            f'<hh:border borderFillIDRef="2" offsetLeft="0" offsetRight="0" offsetTop="0" offsetBottom="0" connect="0" ignoreMargin="0"/>'
            f'</hh:paraPr>')

def border_fill(i, line_type, fill=None):
    b = lambda side: f'<hh:{side} type="{line_type}" width="0.12 mm" color="#000000"/>'
    brush = (f'<hc:fillBrush><hc:winBrush faceColor="{fill}" hatchColor="#000000" alpha="0"/></hc:fillBrush>'
             if fill else '<hc:fillBrush><hc:winBrush faceColor="none" hatchColor="#000000" alpha="0"/></hc:fillBrush>')
    return (f'<hh:borderFill id="{i}" threeD="0" shadow="0" centerLine="NONE" breakCellSeparateLine="0">'
            '<hh:slash type="NONE" Crooked="0" isCounter="0"/><hh:backSlash type="NONE" Crooked="0" isCounter="0"/>'
            + b('leftBorder') + b('rightBorder') + b('topBorder') + b('bottomBorder') +
            '<hh:diagonal type="SOLID" width="0.1 mm" color="#000000"/>' + brush + '</hh:borderFill>')

# borderFill ids: 1 page(none), 2 none, 3 cell, 4 shaded cell
BF_CELL, BF_HEAD = 3, 4

# ---------- section body ----------
pid = [0]

def p(runs_xml, ppr, page_break=False):
    pid[0] += 1
    return (f'<hp:p id="{pid[0]}" paraPrIDRef="{ppr}" styleIDRef="0" pageBreak="{1 if page_break else 0}" '
            f'columnBreak="0" merged="0">{runs_xml}</hp:p>')

def run(text, cpr):
    return f'<hp:run charPrIDRef="{cpr}"><hp:t>{escape(text)}</hp:t></hp:run>'

def text_para(text, size=10.5, bold=False, align='JUSTIFY', prev=0, nxt=0, left=0, indent=0, color='#000000',
              keep_next=False, page_break=False):
    return p(run(text, char_id(size, bold, color)), para_id(align, prev, nxt, left, indent, 160, keep_next), page_break)

tbl_id = [1000]

def table_xml(rows, widths, head_row=False, label_col=False, total_row=False, num_cols=(), align_right=False,
              row_heights=None, tall=False):
    if tall and not row_heights:
        row_heights = [3000] * len(rows)
    tbl_id[0] += 1
    n_rows, n_cols = len(rows), len(widths)
    cells_w = widths
    trs = []
    for r, row in enumerate(rows):
        h = (row_heights[r] if row_heights else 1600)
        tcs = []
        for c, txt in enumerate(row):
            is_head = head_row and r == 0
            shaded = is_head or (label_col and c == 0) or (total_row and r == n_rows - 1)
            if is_head:
                al = 'CENTER'
            elif c in num_cols:
                al = 'RIGHT'
            elif head_row and c == 0:
                al = 'CENTER'
            else:
                al = 'LEFT'
            cell_p = p(run(txt, char_id(11 if tall else 10, shaded)), para_id(al, 0, 0, 0, 0, 130))
            tcs.append(
                f'<hp:tc name="" header="{1 if is_head else 0}" hasMargin="0" protect="0" editable="0" dirty="0" '
                f'borderFillIDRef="{BF_HEAD if shaded else BF_CELL}">'
                f'<hp:subList id="" textDirection="HORIZONTAL" lineWrap="BREAK" vertAlign="CENTER" linkListIDRef="0" '
                f'linkListNextIDRef="0" textWidth="0" textHeight="0" hasTextRef="0" hasNumRef="0">{cell_p}</hp:subList>'
                f'<hp:cellAddr colAddr="{c}" rowAddr="{r}"/><hp:cellSpan colSpan="1" rowSpan="1"/>'
                f'<hp:cellSz width="{cells_w[c]}" height="{h}"/>'
                f'<hp:cellMargin left="425" right="425" top="200" bottom="200"/></hp:tc>')
        trs.append('<hp:tr>' + ''.join(tcs) + '</hp:tr>')
    total_w = sum(cells_w)
    total_h = sum(row_heights) if row_heights else 1600 * n_rows
    tbl = (f'<hp:tbl id="{tbl_id[0]}" zOrder="0" numberingType="TABLE" textWrap="TOP_AND_BOTTOM" textFlow="BOTH_SIDES" '
           f'lock="0" dropcapstyle="None" pageBreak="CELL" repeatHeader="{1 if head_row else 0}" rowCnt="{n_rows}" '
           f'colCnt="{n_cols}" cellSpacing="0" borderFillIDRef="{BF_CELL}" noAdjust="0">'
           f'<hp:sz width="{total_w}" widthRelTo="ABSOLUTE" height="{total_h}" heightRelTo="ABSOLUTE" protect="0"/>'
           f'<hp:pos treatAsChar="1" affectLSpacing="0" flowWithText="1" allowOverlap="0" holdAnchorAndSO="0" '
           f'vertRelTo="PARA" horzRelTo="PARA" vertAlign="TOP" horzAlign="LEFT" vertOffset="0" horzOffset="0"/>'
           f'<hp:outMargin left="0" right="0" top="0" bottom="0"/>'
           f'<hp:inMargin left="425" right="425" top="200" bottom="200"/>' + ''.join(trs) + '</hp:tbl>')
    return p(f'<hp:run charPrIDRef="0">{tbl}<hp:t/></hp:run>',
             para_id('RIGHT' if align_right else 'LEFT', 0, 400, 0, 0, 160))

def split_widths(ratios, total=TABLE_W):
    s = sum(ratios)
    w = [round(total * x / s) for x in ratios]
    w[-1] += total - sum(w)
    return w

body = []
plain = []
for b in content:
    t = b['t']
    if t == 'title':
        body.append(text_para(b['text'], b.get('size', 18), True, 'CENTER', 0, 1200))
        plain.append(b['text'])
    elif t == 'approval':
        roles = b['roles']
        widths = [4500] + [5500] * len(roles)  # same size as the Word version, right-aligned
        rows = [['결재'] + roles, ['서명'] + [(b.get('signs') or [''] * len(roles))[i] or '' for i in range(len(roles))],
                ['일자'] + [(b.get('dates') or ['/'] * len(roles))[i] or '/' for i in range(len(roles))]]
        # shade the role row too
        tbl = table_xml(rows, widths, head_row=True, label_col=True, align_right=True, row_heights=[1700, 3800, 1700])
        body.append(tbl)
    elif t == 'table':
        body.append(table_xml(b['rows'], split_widths(b['w']), head_row=b.get('head', False),
                              label_col=not b.get('head', False), total_row=b.get('total', False),
                              num_cols=tuple(b.get('num', [])), tall=b.get('tall', False)))
        plain.extend(' | '.join(r) for r in b['rows'])
    elif t == 'p':
        al = {'right': 'RIGHT', 'center': 'CENTER'}.get(b.get('align'), 'JUSTIFY')
        body.append(text_para(b['text'], align=al, nxt=300))
        plain.append(b['text'])
    elif t == 'pb':
        body.append(text_para(b['text'], bold=True, align='LEFT', nxt=100, keep_next=True))
        plain.append(b['text'])
    elif t == 'h2':
        body.append(text_para(b['text'], 13, True, 'LEFT', 1000, 400, color='#1F3864', keep_next=True))
        plain.append(b['text'])
    elif t == 'h3':
        body.append(text_para(b['text'], 11, True, 'LEFT', 500, 300, keep_next=True))
        plain.append(b['text'])
    elif t in ('ul', 'ol', 'checks'):
        for i, it in enumerate(b['items'], 1):
            mark = {'ul': '•', 'checks': '□'}.get(t, f'{i}.')
            line = f'{mark} {it}'
            body.append(text_para(line, align='JUSTIFY', nxt=150, left=1600, indent=-1600 + 0))
            plain.append(line)
        body.append(text_para('', nxt=0))
    elif t == 'space':
        body.append(text_para('', size=8, nxt=b['h'] * 100))
    elif t == 'pagebreak':
        pending_break = True
        body.append(None)  # marker: next paragraph starts a new page

# apply page break marker to the following paragraph
final = []
brk = False
for x in body:
    if x is None:
        brk = True
        continue
    if brk:
        x = x.replace('pageBreak="0"', 'pageBreak="1"', 1)
        brk = False
    final.append(x)

SEC_PR = ('<hp:secPr id="" textDirection="HORIZONTAL" spaceColumns="1134" tabStop="8000" tabStopVal="4000" '
          'tabStopUnit="HWPUNIT" outlineShapeIDRef="1" memoShapeIDRef="0" textVerticalWidthHead="0" masterPageCnt="0">'
          '<hp:grid lineGrid="0" charGrid="0" wonggojiFormat="0"/>'
          '<hp:startNum pageStartsOn="BOTH" page="0" pic="0" tbl="0" equation="0"/>'
          '<hp:visibility hideFirstHeader="0" hideFirstFooter="0" hideFirstMasterPage="0" border="SHOW_ALL" fill="SHOW_ALL" '
          'hideFirstPageNum="0" hideFirstEmptyLine="0" showLineNumber="0"/>'
          '<hp:lineNumberShape restartType="0" countBy="0" distance="0" startNumber="0"/>'
          '<hp:pagePr landscape="WIDELY" width="59528" height="84188" gutterType="LEFT_ONLY">'
          '<hp:margin header="2834" footer="2834" gutter="0" left="5669" right="5669" top="4252" bottom="4252"/></hp:pagePr>'
          '<hp:footNotePr><hp:autoNumFormat type="DIGIT" userChar="" prefixChar="" suffixChar=")" supscript="0"/>'
          '<hp:noteLine length="-1" type="SOLID" width="0.12 mm" color="#000000"/>'
          '<hp:noteSpacing betweenNotes="283" belowLine="567" aboveLine="850"/>'
          '<hp:numbering type="CONTINUOUS" newNum="1"/><hp:placement place="EACH_COLUMN" beneathText="0"/></hp:footNotePr>'
          '<hp:endNotePr><hp:autoNumFormat type="DIGIT" userChar="" prefixChar="" suffixChar=")" supscript="0"/>'
          '<hp:noteLine length="14692344" type="SOLID" width="0.12 mm" color="#000000"/>'
          '<hp:noteSpacing betweenNotes="0" belowLine="567" aboveLine="850"/>'
          '<hp:numbering type="CONTINUOUS" newNum="1"/><hp:placement place="END_OF_DOCUMENT" beneathText="0"/></hp:endNotePr>'
          + ''.join(f'<hp:pageBorderFill type="{k}" borderFillIDRef="1" textBorder="PAPER" headerInside="0" footerInside="0" '
                    f'fillArea="PAPER"><hp:offset left="1417" right="1417" top="1417" bottom="1417"/></hp:pageBorderFill>'
                    for k in ('BOTH', 'EVEN', 'ODD')) +
          '</hp:secPr><hp:ctrl><hp:colPr id="" type="NEWSPAPER" layout="LEFT" colCount="1" sameSz="1" sameGap="0"/></hp:ctrl>')

# put secPr into the first paragraph as its own leading run
first = final[0]
i = first.index('<hp:run ')
final[0] = first[:i] + f'<hp:run charPrIDRef="0">{SEC_PR}</hp:run>' + first[i:]

section = f'{XMLDECL}<hs:sec {NS}>' + ''.join(final) + '</hs:sec>'

# ---------- header ----------
langs = ['HANGUL', 'LATIN', 'HANJA', 'JAPANESE', 'OTHER', 'SYMBOL', 'USER']
fontfaces = ''.join(
    f'<hh:fontface lang="{l}" fontCnt="1"><hh:font id="0" face="{FONT}" type="TTF" isEmbedded="0">'
    '<hh:typeInfo familyType="FCAT_GOTHIC" weight="6" proportion="4" contrast="0" strokeVariation="1" armStyle="1" '
    'letterform="1" midline="1" xHeight="1"/></hh:font></hh:fontface>' for l in langs)
border_fills = (border_fill(1, 'NONE').replace('<hc:fillBrush><hc:winBrush faceColor="none" hatchColor="#000000" alpha="0"/></hc:fillBrush>', '')
                + border_fill(2, 'NONE') + border_fill(3, 'SOLID') + border_fill(4, 'SOLID', HEAD_FILL))
numbering = ('<hh:numberings itemCnt="1"><hh:numbering id="1" start="0">' + ''.join(
    f'<hh:paraHead start="1" level="{lv}" align="LEFT" useInstWidth="1" autoIndent="1" widthAdjust="0" '
    f'textOffsetType="PERCENT" textOffset="50" numFormat="DIGIT" charPrIDRef="4294967295" checkable="0">^{lv}.</hh:paraHead>'
    for lv in range(1, 8)) + '</hh:numbering></hh:numberings>')

header = (f'{XMLDECL}<hh:head {NS} version="1.4" secCnt="1">'
          '<hh:beginNum page="1" footnote="1" endnote="1" pic="1" tbl="1" equation="1"/><hh:refList>'
          f'<hh:fontfaces itemCnt="7">{fontfaces}</hh:fontfaces>'
          f'<hh:borderFills itemCnt="4">{border_fills}</hh:borderFills>'
          f'<hh:charProperties itemCnt="{len(char_props)}">' + ''.join(char_pr_xml(i, k) for i, k in enumerate(char_props)) +
          '</hh:charProperties>'
          '<hh:tabProperties itemCnt="1"><hh:tabPr id="0" autoTabLeft="0" autoTabRight="0"/></hh:tabProperties>'
          + numbering +
          f'<hh:paraProperties itemCnt="{len(para_props)}">' + ''.join(para_pr_xml(i, k) for i, k in enumerate(para_props)) +
          '</hh:paraProperties>'
          '<hh:styles itemCnt="1"><hh:style id="0" type="PARA" name="바탕글" engName="Normal" paraPrIDRef="0" '
          'charPrIDRef="0" nextStyleIDRef="0" langID="1042" lockForm="0"/></hh:styles>'
          '</hh:refList><hh:compatibleDocument targetProgram="HWP201X"><hh:layoutCompatibility/></hh:compatibleDocument>'
          '<hh:docOption><hh:linkinfo path="" pageInherit="0" footnoteInherit="0"/></hh:docOption>'
          '<hh:trackchageConfig flags="56"/></hh:head>')

version = (f'{XMLDECL}<hv:HCFVersion xmlns:hv="http://www.hancom.co.kr/hwpml/2011/version" tagetApplication="WORDPROCESSOR" '
           'major="5" minor="1" micro="0" buildNumber="1" os="1" xmlVersion="1.4" application="Hancom Office Hangul" '
           'appVersion="11, 0, 0, 8969 WIN32LEWindows_10"/>')
container = (f'{XMLDECL}<ocf:container xmlns:ocf="urn:oasis:names:tc:opendocument:xmlns:container" '
             'xmlns:hpf="http://www.hancom.co.kr/schema/2011/hpf"><ocf:rootfiles>'
             '<ocf:rootfile full-path="Contents/content.hpf" media-type="application/hwpml-package+xml"/>'
             '<ocf:rootfile full-path="Preview/PrvText.txt" media-type="text/plain"/>'
             '<ocf:rootfile full-path="META-INF/container.rdf" media-type="application/rdf+xml"/>'
             '</ocf:rootfiles></ocf:container>')
manifest = f'{XMLDECL}<odf:manifest xmlns:odf="urn:oasis:names:tc:opendocument:xmlns:manifest:1.0"/>'
rdf = (f'{XMLDECL}<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
       '<rdf:Description rdf:about=""><ns0:hasPart xmlns:ns0="http://www.hancom.co.kr/hwpml/2016/meta/pkg#" rdf:resource="Contents/header.xml"/></rdf:Description>'
       '<rdf:Description rdf:about="Contents/header.xml"><rdf:type rdf:resource="http://www.hancom.co.kr/hwpml/2016/meta/pkg#HeaderFile"/></rdf:Description>'
       '<rdf:Description rdf:about=""><ns0:hasPart xmlns:ns0="http://www.hancom.co.kr/hwpml/2016/meta/pkg#" rdf:resource="Contents/section0.xml"/></rdf:Description>'
       '<rdf:Description rdf:about="Contents/section0.xml"><rdf:type rdf:resource="http://www.hancom.co.kr/hwpml/2016/meta/pkg#SectionFile"/></rdf:Description>'
       '<rdf:Description rdf:about=""><rdf:type rdf:resource="http://www.hancom.co.kr/hwpml/2016/meta/pkg#Document"/></rdf:Description>'
       '</rdf:RDF>')
hpf = (f'{XMLDECL}<opf:package {NS} version="" unique-identifier="" id=""><opf:metadata>'
       f'<opf:title>{escape(content[0]["text"])}</opf:title><opf:language>ko</opf:language>'
       '<opf:meta name="creator" content="text"/><opf:meta name="subject" content="text"/>'
       '<opf:meta name="description" content="text"/><opf:meta name="keyword" content="text"/></opf:metadata>'
       '<opf:manifest><opf:item id="header" href="Contents/header.xml" media-type="application/xml"/>'
       '<opf:item id="section0" href="Contents/section0.xml" media-type="application/xml"/>'
       '<opf:item id="settings" href="settings.xml" media-type="application/xml"/></opf:manifest>'
       '<opf:spine><opf:itemref idref="header" linear="yes"/><opf:itemref idref="section0"/></opf:spine></opf:package>')
settings = (f'{XMLDECL}<ha:HWPApplicationSetting xmlns:ha="http://www.hancom.co.kr/hwpml/2011/app" '
            'xmlns:config="urn:oasis:names:tc:opendocument:xmlns:config:1.0">'
            '<ha:CaretPosition listIDRef="0" paraIDRef="0" pos="0"/></ha:HWPApplicationSetting>')

with zipfile.ZipFile(OUT, 'w') as z:
    z.writestr(zipfile.ZipInfo('mimetype'), 'application/hwp+zip', compress_type=zipfile.ZIP_STORED)
    z.writestr('version.xml', version, compress_type=zipfile.ZIP_STORED)
    for name, data in [('Contents/header.xml', header), ('Contents/section0.xml', section),
                       ('Preview/PrvText.txt', '\r\n'.join(plain)[:1000]), ('settings.xml', settings),
                       ('META-INF/container.rdf', rdf), ('Contents/content.hpf', hpf),
                       ('META-INF/container.xml', container), ('META-INF/manifest.xml', manifest)]:
        z.writestr(name, data, compress_type=zipfile.ZIP_DEFLATED)
print('wrote', OUT, 'charPr', len(char_props), 'paraPr', len(para_props))
