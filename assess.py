import json
from pathlib import Path
from assistant import answer

CASES = [
    ('What does the diagnostic LED pattern of three rapid red flashes followed by two solid amber flashes indicate on the X9 flight controller?', ['Primary IMU Magnetometer Calibration Fault', 'Compass Interference Lockout', 'ERR_IMU_MAG_07'], [12]),
    ('Can the AeroVantage X9 be used for underwater sonar mapping at a depth of 50 metres?', [], []),
    ('At what minimum per-cell voltage, in volts, does the X9 trigger a forced emergency Return-to-Home (RTH) landing?', ['3.45 Volts per cell'], [29]),
    ('What is the maximum sustained wind speed at which the X9 is certified to operate safely?', ['38 knots', '70 km/h', '19.5 m/s'], [44]),
    ('Who is the current Chief Executive Officer of DJI Innovations?', [], []),
]

if __name__ == '__main__':
    rows = []
    for i, (question, expected, pages) in enumerate(CASES, 1):
        result = answer(question)
        ok = result['sources'] == pages and (
            all(term in result['answer'] for term in expected) if pages
            else result['answer'] == '[not found]')
        print(f"Q{i}  {'PASS' if ok else 'FAIL'}  {question}")
        print(result['answer'])
        print('Sources', result['sources'], '\n')
        rows.append(dict(question=question, **result, passed=ok))
    Path('results.json').write_text(json.dumps(rows, indent=2) + '\n')
    if not all(row['passed'] for row in rows):
        raise SystemExit(1)
