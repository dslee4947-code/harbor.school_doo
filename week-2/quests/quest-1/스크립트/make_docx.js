const fs = require('fs');
const d = require('docx');
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, AlignmentType,
  BorderStyle, ShadingType, LevelFormat, HeadingLevel, VerticalAlign, PageBreak } = d;

const content = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const out = process.argv[3];
const FONT = '맑은 고딕';
const TW = 9638; // A4 width minus 2cm margins each side (DXA)
const border = { style: BorderStyle.SINGLE, size: 4, color: '808080' };
const borders = { top: border, bottom: border, left: border, right: border };
const HEAD_FILL = 'E7EEF7';

const run = (text, o = {}) => new TextRun({ text, font: FONT, size: o.size || 21, bold: o.bold });
const para = (text, o = {}) => new Paragraph({
  alignment: o.align === 'right' ? AlignmentType.RIGHT : o.align === 'center' ? AlignmentType.CENTER : o.align === 'both' ? AlignmentType.BOTH : undefined,
  spacing: { before: 0, after: o.after ?? 0, line: 300 },
  children: [run(text, o)],
});

function cell(text, width, o = {}) {
  return new TableCell({
    borders, width: { size: width, type: WidthType.DXA },
    shading: o.fill ? { fill: o.fill, type: ShadingType.CLEAR, color: 'auto' } : undefined,
    margins: o.tall ? { top: 200, bottom: 200, left: 200, right: 200 } : { top: 60, bottom: 60, left: 100, right: 100 },
    verticalAlign: VerticalAlign.CENTER,
    children: [para(text, { bold: o.bold, align: o.align, size: o.tall ? 22 : 20 })],
  });
}

function table(b) {
  const sum = b.w.reduce((a, x) => a + x, 0);
  const cols = b.w.map(x => Math.round(TW * x / sum));
  cols[cols.length - 1] += TW - cols.reduce((a, x) => a + x, 0);
  const rows = b.rows.map((r, i) => {
    const isHead = b.head && i === 0;
    const isTotal = b.total && i === b.rows.length - 1;
    return new TableRow({
      tableHeader: isHead,
      children: r.map((t, j) => {
        const labelCol = !b.head && j === 0;
        const num = (b.num || []).includes(j) && !isHead;
        return cell(t, cols[j], {
          tall: b.tall,
          fill: isHead || labelCol || isTotal ? HEAD_FILL : undefined,
          bold: isHead || labelCol || isTotal,
          align: isHead ? 'center' : num ? 'right' : (b.head && j === 0 ? 'center' : undefined),
        });
      }),
    });
  });
  return new Table({ width: { size: TW, type: WidthType.DXA }, columnWidths: cols, rows });
}

function approval(b) {
  const labelW = 900, boxW = 1100; // compact, right-aligned
  const total = labelW + boxW * b.roles.length;
  const cols = [labelW, ...b.roles.map(() => boxW)];
  const mk = (label, vals, h) => new TableRow({
    height: { value: h, rule: 'atLeast' },
    children: [cell(label, labelW, { fill: HEAD_FILL, bold: true, align: 'center' }),
      ...vals.map(v => cell(v, boxW, { align: 'center', fill: label === '결재' ? HEAD_FILL : undefined, bold: label === '결재' }))],
  });
  return new Table({
    width: { size: total, type: WidthType.DXA }, columnWidths: cols, alignment: AlignmentType.RIGHT,
    rows: [mk('결재', b.roles, 340), mk('서명', b.roles.map((_, i) => (b.signs || [])[i] || ''), 760), mk('일자', b.roles.map((_, i) => (b.dates || [])[i] || '/'), 340)],
  });
}

const numbering = [
  { reference: 'bul', levels: [{ level: 0, format: LevelFormat.BULLET, text: '•', alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 500, hanging: 300 } } } }] },
  { reference: 'chk', levels: [{ level: 0, format: LevelFormat.BULLET, text: '□', alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 500, hanging: 300 } } } }] },
];
const children = [];
let breakNext = false;
const takeBreak = () => { const b = breakNext; breakNext = false; return b; };
const gap = () => children.push(para('', { after: 0 }));
for (const b of content) {
  switch (b.t) {
    case 'title':
      children.push(new Paragraph({ pageBreakBefore: takeBreak(), alignment: AlignmentType.CENTER, spacing: { before: 0, after: 300 },
        children: [new TextRun({ text: b.text, font: FONT, size: (b.size || 18) * 2, bold: true })] }));
      break;
    case 'approval': children.push(approval(b)); break;
    case 'table': children.push(table(b)); gap(); break;
    case 'space': children.push(new Paragraph({ spacing: { before: 0, after: b.h * 20, line: 240 }, children: [] })); break;
    case 'p': children.push(para(b.text, { align: b.align || 'both', after: 120 })); break;
    case 'pb': children.push(para(b.text, { bold: true, after: 60 })); break;
    case 'h2': children.push(new Paragraph({ pageBreakBefore: takeBreak(), heading: HeadingLevel.HEADING_1, children: [new TextRun(b.text)] })); break;
    case 'h3': children.push(new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(b.text)] })); break;
    case 'ul': case 'ol': case 'checks': {
      const ref = b.t === 'ul' ? 'bul' : b.t === 'checks' ? 'chk' : 'num' + children.length;
      if (b.t === 'ol') numbering.push(numCfg(ref));
      for (const it of b.items) children.push(new Paragraph({ numbering: { reference: ref, level: 0 },
        spacing: { after: 60, line: 300 }, children: [run(it)] }));
      gap();
      break;
    }
    case 'pagebreak': breakNext = true; break;
  }
}
function numCfg(ref) {
  return { reference: ref, levels: [{ level: 0, format: LevelFormat.DECIMAL, text: '%1.', alignment: AlignmentType.LEFT,
    style: { paragraph: { indent: { left: 500, hanging: 300 } } } }] };
}

const doc = new Document({
  styles: {
    default: { document: { run: { font: FONT, size: 21 } } },
    paragraphStyles: [
      { id: 'Heading1', name: 'Heading 1', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { font: FONT, size: 26, bold: true, color: '1F3864' },
        paragraph: { spacing: { before: 300, after: 120 }, keepNext: true, outlineLevel: 0 } },
      { id: 'Heading2', name: 'Heading 2', basedOn: 'Normal', next: 'Normal', quickFormat: true,
        run: { font: FONT, size: 22, bold: true },
        paragraph: { spacing: { before: 200, after: 100 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: numbering },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
    children,
  }],
});
Packer.toBuffer(doc).then(buf => { fs.writeFileSync(out, buf); console.log('wrote', out); });
