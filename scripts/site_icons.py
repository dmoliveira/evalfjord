"""Inline, font-independent icons, including when browsing the site offline."""

paths = {
    'arrow': 'M4 12h16m-6-6 6 6-6 6',
    'external': 'M6 18 18 6M7 6h11v11',
    'down': 'M6 6l12 12M7 18h11V7',
    'bookmark': 'M6 3h12q1 0 1 1v17l-7-5-7 5V4q0-1 1-1Z',
    'sliders': 'M3 6h4m4 0h10M3 12h10m4 0h4M3 18h5m4 0h9M9 4a2 2 0 1 1 0 4 2 2 0 1 1 0-4zm6 6a2 2 0 1 1 0 4 2 2 0 1 1 0-4zm-5 6a2 2 0 1 1 0 4 2 2 0 1 1 0-4Z',
    'sort': 'M12 20V4m-7 7 7-7 7 7',
    'plus': 'M4 12h16M12 4v16',
    'minus': 'M4 12h16',
    'chevron': 'm9 6 6 6-6 6',
    'menu': 'M3 7h18M3 17h18',
    'close': 'm5 5 14 14M5 19 19 5',
    'check': 'm5 12 4.5 4.5L19 7',
    'terminal': 'm4 6 6 6-6 6m9 0h7',
    'copy': 'M10 8h9q2 0 2 2v9q0 2-2 2h-9q-2 0-2-2v-9q0-2 2-2ZM15 5v-.5Q15 3 13 3H5Q3 3 3 5v8q0 2 2 2',
    'book': 'M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5q-6-2-10 1Zm0 0v14',
    'grid': 'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
    'table': 'M4 5h1m4 0h12M4 12h1m4 0h12M4 19h1m4 0h12',
    'search': 'M17.5 10a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0ZM15.5 15.5 21 21',
    'reset': 'M3 4v6h6m-6 0a9 9 0 1 1 1 6',
    'layers': 'm12 2 10 5-10 5L2 7Zm-10 10 10 5 10-5M2 17l10 5 10-5',
    'code': 'M7 7 2 12l5 5m10-10 5 5-5 5m-3-14-4 18',
    'decision': 'm12 3 4 4-4 4-4-4Zm0 8v3m-7 3v-3h14v3M3 17h4v4H3zm14 0h4v4h-4z',
    'qa': 'M3 6q0-3 3-3h12q3 0 3 3v9q0 3-3 3H9l-6 4Zm6 3a3 3 0 1 1 5 2q-2 1-2 2m0 2h.01',
    'reasoning': 'M9 18c0-4-4-4-4-9a7 7 0 0 1 14 0c0 5-4 5-4 9Zm1 3h4M9 10l3 3 3-3m-3 3v5',
    'maths': 'M19 7V4H5l8 8-8 8h14v-3',
    'routing': 'M4 20v-4q0-4 4-4h8q4 0 4-4V4m-3 3 3-3 3 3M4 4v4q0 4 4 4m8 0q4 0 4 4v4',
    'safety': 'M12 2Q8 5 4 5v6q0 7 8 11 8-4 8-11V5q-4 0-8-3Zm-4 10 3 3 5-6',
    'tools': 'M14 3a6 6 0 0 0-5 8L3 17a2.8 2.8 0 0 0 4 4l6-6a6.5 6.5 0 0 0 8-9l-5 5-3-3 5-5q-2-1-4 0Z',
    'context': 'M4 3h12v14H4zm4 18h12V7M7 7h6m-6 4h4',
    'instruction': 'm2 6 2 2 4-5m3 3h10M2 13l2 2 4-5m3 3h10m-10 6h10M4 19h.01',
    'memory': 'M20 6c0 4-16 4-16 0s16-4 16 0Zm0 0v12c0 4-16 4-16 0V6m16 6c0 4-16 4-16 0',
}
paths['knowledge'] = paths['book']
paths['retrieval'] = paths['search']
paths['language'] = paths['layers']


def icon(name):
    return (f'<svg class="icon" viewBox="0 0 24 24" aria-hidden="true">'
            f'<path d="{paths[name]}"/></svg>')
