"""Embed just the Chinese and Latin glyphs used on the contact sheets.

The system Noto CJK collections have CFF outlines. ReportLab uses TrueType
subsets, so we convert the selected SC contours in memory with fontTools.
No loose font, complete collection or external font URL is distributed.
"""
from pathlib import Path
import io
from fontTools.ttLib import TTFont
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.pens.cu2quPen import Cu2QuPen
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont as PdfFont


def register(text,styles=('Serif-Bold','Sans-Regular','Sans-Bold'),folder=Path('/usr/share/fonts/opentype/noto')):
    keep=set(range(32,127))
    keep.update(ord(c) for c in text if c.isprintable() or c in '\u3000\xa0')
    result=[]
    for style in styles:
        family,weight=style.split('-')
        label='Gulou'+family+weight
        src=TTFont(folder/('Noto'+family+'CJK-'+weight+'.ttc'),fontNumber=2,lazy=True)
        codes=src.getBestCmap()
        missing=sorted(c for c in keep if c not in codes)
        if missing:raise ValueError(('Characters unavailable in '+style,''.join(map(chr,missing))))
        order=['.notdef',*sorted({codes[c] for c in keep})]
        names={g:'g'+str(i) if i else '.notdef' for i,g in enumerate(order)}
        upem=src['head'].unitsPerEm
        parts=src.getGlyphSet()
        curves={};metrics={}
        hmtx=src['hmtx']
        for g in order:
            target=TTGlyphPen(None)
            convert=Cu2QuPen(target,max_err=upem*.00052,reverse_direction=True)
            parts[g].draw(convert)
            curves[names[g]]=target.glyph()
            metrics[names[g]]=hmtx[g]
        builder=FontBuilder(upem,isTTF=True)
        builder.setupGlyphOrder(list(names.values()))
        builder.setupCharacterMap({c:names[codes[c]] for c in sorted(keep)})
        builder.setupGlyf(curves)
        builder.setupHorizontalMetrics(metrics)
        a=src['hhea'].ascent;d=src['hhea'].descent
        builder.setupHorizontalHeader(ascent=a,descent=d)
        # Retain the upstream copyright and licence for the embedded subset.
        original=src['name'].getDebugName
        builder.setupNameTable(dict(familyName='Gulou Proof '+family,styleName=weight,psName=label,
            uniqueFontIdentifier='NJU06-'+label,fullName='Gulou Proof '+family+' '+weight,
            copyright=original(0) or '',version='Version 1.000',
            description='Subset of '+(original(6) or style)+' with quadratic contours for this document.',
            licenseDescription=original(13) or 'SIL Open Font License, version 1.1.',
            licenseInfoURL=original(14) or 'https://openfontlicense.org/'))
        builder.setupOS2(sTypoAscender=src['OS/2'].sTypoAscender,sTypoDescender=src['OS/2'].sTypoDescender,
                         usWinAscent=a,usWinDescent=-d,usWeightClass=src['OS/2'].usWeightClass,fsType=0)
        builder.setupPost();builder.setupMaxp()
        fp=io.BytesIO()
        builder.font.save(fp);fp.seek(0)
        pdfmetrics.registerFont(PdfFont(label,fp))
        src.close()
        result.append(label)
    return result
