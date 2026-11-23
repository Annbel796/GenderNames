"""Reproducible, synthetic-only name association enrichment experiment."""
import argparse
import csv
import json
from collections import Counter
from pathlib import Path

UNKNOWN = -1


def read_csv(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def write_csv(path, rows, fields):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def first_name(fullname):
    """Rule-only extraction for tabular lookups; not robust to reversed name order."""
    parts = fullname.strip().split()
    return parts[0].casefold() if parts else ''


def dictionary_predict(fullname, lookup):
    gender = lookup.get(first_name(fullname), UNKNOWN)
    return {'gender': gender, 'confidence': 1.0 if gender != UNKNOWN else 0.0}


def load_lookup(path):
    lookup = {}
    for row in read_csv(path):
        key = row['given_name'].strip().casefold()
        value = int(row['associated_gender'])
        if value not in (1, 2):
            raise ValueError(f'Invalid lookup value for {key}')
        if key in lookup and lookup[key] != value:
            raise ValueError(f'Conflicting lookup values for {key}')
        lookup[key] = value
    return lookup


def ai_predict(fullname, provider):
    if provider == 'off':
        return {'gender': UNKNOWN, 'confidence': 0.0, 'firstname': '', 'lastname': '', 'reasoning': 'AI not enabled'}
    if provider == 'openai':
        from .ai_provider import classify_with_openai
        return classify_with_openai(fullname)
    raise ValueError('Unknown AI provider')


def metrics(rows, key):
    n = len(rows)
    classified = [r for r in rows if int(r[key]) != UNKNOWN]
    matched = sum(int(r[key]) == int(r['known_gender']) for r in classified)
    mismatch = len(classified) - matched
    return {
        'records': n,
        'classified': len(classified),
        'unknown': n - len(classified),
        'coverage': round(len(classified) / n, 4) if n else None,
        'accuracy_on_classified': round(matched / len(classified), 4) if classified else None,
        'mismatch_rate_on_classified': round(mismatch / len(classified), 4) if classified else None,
        'mismatches': mismatch,
    }


def run(data_dir, output_dir, ai_provider='off'):
    data_dir, output_dir = Path(data_dir), Path(output_dir)
    original = read_csv(data_dir / 'original_synthetic.csv')
    if len(set(r['record_id'] for r in original)) != len(original):
        raise ValueError('record_id must be unique')
    internal = load_lookup(data_dir / 'internal_name_reference.csv')
    external = load_lookup(data_dir / 'external_name_reference.csv')

    # Create genuinely blinded inference input: no ground truth column can reach the predictors.
    blinded = [{'record_id': r['record_id'], 'fullname': r['fullname']} for r in original]
    write_csv(output_dir / 'blinded_input.csv', blinded, ['record_id', 'fullname'])

    # External-source backtest independently enriches ALL blinded records.
    external_shadow = []
    for row in blinded:
        prediction = dictionary_predict(row['fullname'], external)
        external_shadow.append({**row, 'external_gender': prediction['gender']})
    write_csv(output_dir / 'external_enriched.csv', external_shadow,
              ['record_id', 'fullname', 'external_gender'])

    # Production-like cascade: internal -> external (unresolved) -> optional AI.
    final = []
    for row in blinded:
        p = dictionary_predict(row['fullname'], internal)
        source = 'internal' if p['gender'] != UNKNOWN else 'unknown'
        if p['gender'] == UNKNOWN:
            p = dictionary_predict(row['fullname'], external)
            if p['gender'] != UNKNOWN:
                source = 'external'
        if p['gender'] == UNKNOWN and ai_provider != 'off':
            p = ai_predict(row['fullname'], ai_provider)
            if p['gender'] != UNKNOWN:
                source = 'ai'
        final.append({**row, 'predicted_gender': p['gender'],
                      'confidence': p['confidence'], 'prediction_source': source})
    write_csv(output_dir / 'final_enriched.csv', final,
              ['record_id', 'fullname', 'predicted_gender', 'confidence', 'prediction_source'])

    original_by_id = {row['record_id']: row for row in original}
    comparisons = []
    for shadow, prediction in zip(external_shadow, final):
        rid = shadow['record_id']
        truth = int(original_by_id[rid]['known_gender'])
        comparisons.append({
            'record_id': rid, 'known_gender': truth,
            'external_gender': shadow['external_gender'],
            'external_matches': (int(shadow['external_gender']) == truth) if int(shadow['external_gender']) != UNKNOWN else '',
            'predicted_gender': prediction['predicted_gender'],
            'final_matches': (int(prediction['predicted_gender']) == truth) if int(prediction['predicted_gender']) != UNKNOWN else '',
            'prediction_source': prediction['prediction_source'],
        })
    write_csv(output_dir / 'evaluation.csv', comparisons,
              ['record_id', 'known_gender', 'external_gender', 'external_matches',
               'predicted_gender', 'final_matches', 'prediction_source'])
    report_rows = [
        {'known_gender': r['known_gender'], 'external_gender': r['external_gender'],
         'predicted_gender': r['predicted_gender']} for r in comparisons
    ]
    report = {
        'disclaimer': 'Synthetic benchmark. Labels describe name associations, not actual gender identity.',
        'external_backtest': metrics(report_rows, 'external_gender'),
        'final_cascade': metrics(report_rows, 'predicted_gender'),
        'source_counts': dict(Counter(r['prediction_source'] for r in final)),
        'ai_provider': ai_provider,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / 'metrics.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    return report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--data-dir', default='data')
    parser.add_argument('--output-dir', default='outputs')
    parser.add_argument('--ai', choices=['off', 'openai'], default='off')
    args = parser.parse_args()
    print(json.dumps(run(args.data_dir, args.output_dir, args.ai), indent=2))


if __name__ == '__main__':
    main()
