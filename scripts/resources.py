"""Resolve curated links offline, keeping host downloads separate from CLI locks."""
from urllib.parse import urlsplit

HF = 'https://huggingface.co/datasets/'
GITHUB = 'https://github.com/'
ARXIV = 'https://arxiv.org/abs/'

KINDS = {
    'download': 'Direct download',
    'files': 'Dataset files',
    'access': 'Access request',
    'guide': 'Data guide',
    'dataset': 'Hugging Face',
    'github': 'GitHub',
    'paper': 'Research paper',
    'blog': 'Blog post',
    'video': 'Video',
    'project': 'Project website',
    'leaderboard': 'Leaderboard',
}


def file_format(url):
    filename = urlsplit(url).path.rsplit('/', 1)[-1]
    for suffix in ('jsonl.gz', 'tar.gz', 'tar.xz'):
        if filename.endswith('.' + suffix):
            return suffix.upper()
    extension = filename.split('.')[-1]
    return {'parquet': 'Parquet', 'label': 'text file'}.get(extension, extension.upper())


def resources_for(item, entry, publications):
    links = []
    source = item['source']
    hf = source if source.startswith(HF) else None
    if 'hf' in entry:
        hf = HF + entry['hf']
    gated = entry.get('gated') or (item['provider'] or {}).get('gated')

    def add(kind, url, detail, label=None):
        parsed = urlsplit(url)
        assert kind in KINDS and detail.strip(), item['id']
        assert parsed.scheme == 'https' and parsed.hostname and parsed.username is None, url
        assert url not in {link['url'] for link in links}, (item['id'], url)
        links.append(dict(kind=kind, label=label or KINDS[kind], detail=detail, url=url))

    lock = item['download']
    if gated:
        assert hf and not lock and not {'file', 'files'} & entry.keys(), item['id']
        add('access', hf, 'Hugging Face · ' + hf.removeprefix(HF), 'Request dataset access')
    elif lock:
        assert 'file' not in entry, item['id']
        url = lock['url']
        add('download', url, f"Verified by EvalFjord · {url.rsplit('/', 1)[-1]}", 'Download ' + file_format(url))
    elif 'file' in entry:
        detail, url = entry['file']
        if not url.startswith('https://'):
            assert hf and not url.startswith('/') and '..' not in url.split('/'), item['id']
            url = f'{hf}/resolve/main/{url}?download=true'
        add('download', url, detail + ' · ' + urlsplit(url).hostname, 'Download ' + file_format(url))

    for kind in ('files', 'guide'):
        if kind in entry:
            detail, url = entry[kind]
            add(kind, url, detail)
    if hf and not gated:
        add('dataset', hf, hf.removeprefix(HF), 'Hugging Face dataset')
    if source.startswith(GITHUB) or 'github' in entry:
        url = GITHUB + entry['github'] if 'github' in entry else source
        add('github', url, '/'.join(url.removeprefix(GITHUB).split('/')[:2]))

    paper = ARXIV + entry['arxiv'] if 'arxiv' in entry else entry.get('paper')
    if source.startswith(ARXIV):
        paper = source
    if paper:
        label = 'arXiv · ' + paper.removeprefix(ARXIV) if paper.startswith(ARXIV) else 'Research paper'
        add('paper', paper, publications[paper], label)
    if 'blog' in entry:
        add('blog', entry['blog'], publications[entry['blog']])
    if 'video' in entry:
        detail, url = entry['video']
        add('video', url, detail)
    for kind in ('project', 'leaderboard'):
        if kind in entry:
            url = entry[kind]
            add(kind, url, urlsplit(url).hostname.removeprefix('www.'))
    if not source.startswith((GITHUB, HF, ARXIV)):
        add(entry.get('source_kind', 'project'), source, urlsplit(source).hostname.removeprefix('www.'))
    assert source in {link['url'] for link in links}, item['id']
    assert links[0]['kind'] in ('download', 'files', 'access', 'guide'), item['id']
    return links
