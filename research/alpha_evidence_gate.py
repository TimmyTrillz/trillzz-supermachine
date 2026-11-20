"""Build a research intake inventory without reading reserved source paths."""
import argparse
from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
from zipfile import ZipFile

REGISTRY = Path(__file__).with_name('strategy_registry.json')
INTAKE = Path(__file__).with_name('alpha_candidate_intake.json')
ARTIFACTS = {
    'evtradelabs-data-2026-11-19.zip': 'EV D1 AUDUSD 2017–2020',
    'evtradelabs-data-2026-11-20.zip': 'EV H1 AUDUSD, USDJPY, USDCHF 2017–2020',
    'AUDUSD_TICKS_OCT2026.zip': 'Previously inspected October 2026 AUDUSD ticks',
    'TRILLZZ_H1_RESEARCH_HANDOFF_20261120.zip': 'Provisional cost and source-hour assumptions',
}


def inventory(root):
    reports = {}
    for name, scope in ARTIFACTS.items():
        paths = list(root.rglob(name))
        if len(paths) != 1:
            raise ValueError(f'expected one accessible archive: {name}')
        path, = paths
        with path.open('rb') as stream:
            digest = file_digest(stream, 'sha256').hexdigest()
        row = dict(scope=scope, sha256=digest)
        if name.startswith('evtradelabs'):
            with ZipFile(path) as archive:
                manifest = json.loads(archive.read('manifest.json'))
            row.update(attribution_source=manifest['source'], manifest_license=manifest['license'],
                       declared_coverage=[f"{item['symbol']}/{item['tf']}/{item['year']}"
                                          for item in manifest['files']])
        reports[name] = row
    return reports


DEVELOPMENT_REFERENCES = (
    'mechanism_evidence', 'source_integrity_and_rights_review', 'available_time_review',
    'matched_bid_ask_review', 'provisional_cost_and_risk_spec', 'capacity_review',
    'frozen_rule_and_controls',
)


def development_status(row):
    """Report documentary readiness. External evidence still needs human verification."""
    refs = row.get('development_references', {})
    missing_refs = [name for name in DEVELOPMENT_REFERENCES
                    if not isinstance(refs.get(name), str) or not refs[name].strip()]
    blockers = row.get('development_blockers', [])
    return dict(
        status='blocked' if blockers or missing_refs else 'provisional_review_only',
        declared_blockers=blockers,
        missing_references=missing_refs,
        promotion_status='not_certified_by_this_report',
        live_status='outside_research_scope',
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('private_archive_root', type=Path)
    args = parser.parse_args()
    registry = json.loads(REGISTRY.read_bytes())
    rows = registry['entries']
    if len({row['id'] for row in rows}) != len(rows):
        raise ValueError('duplicate strategy registry identifier')
    candidates = json.loads(INTAKE.read_bytes())
    review = {name: development_status(row) for name, row in candidates.items()}
    eligible = [name for name, result in review.items() if result['status'] == 'provisional_review_only']
    print(json.dumps(dict(
        classification='documentary intake, not independent authentication or trading permission',
        decision='provisional_review_only' if eligible else 'blocked_before_preregistration',
        tier_assessment=review,
        eligible_for_review=eligible,
        candidates=candidates,
        evidence_levels=Counter(row['evidence_level'] for row in rows),
        visible_overlap_groups=Counter(row['overlap_group'] for row in rows),
        files=inventory(args.private_archive_root),
        required_net_usd_per_close={n: 400 / n for n in (50, 100, 200, 400)},
    ), ensure_ascii=False, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
