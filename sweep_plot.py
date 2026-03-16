import struct
import time
from datetime import datetime

import matplotlib.pyplot as plt
import matplotlib.ticker as ticker
import numpy as np
import serial

PORT = '/dev/ttyACM0'
BAUD = 115200
SCALE = 174  # tinySA4 / Ultra+: dBm = raw/32 - 174


def scanraw(s: serial.Serial, start_hz: int, stop_hz: int, points: int) -> tuple[np.ndarray, np.ndarray]:
    """Sweep via scanraw; gibt (Frequenzen Hz, Pegel dBm) zurück."""
    freqs = np.linspace(start_hz, stop_hz, points)

    s.reset_input_buffer()
    s.write(f'scanraw {start_hz} {stop_hz} {points}\r\n'.encode())

    buf = b''
    deadline = time.time() + max(15, points * 0.05)
    while time.time() < deadline:
        buf += s.read(max(1, s.in_waiting))
        if b'}' in buf:
            break
        time.sleep(0.05)

    start = buf.find(b'{')
    end   = buf.find(b'}')
    if start < 0 or end <= start:
        raise RuntimeError('Keine gültigen Daten von scanraw empfangen')

    data = buf[start + 1:end]
    if len(data) < points * 3:
        raise RuntimeError(f'Zu wenig Daten: {len(data)} Bytes für {points} Punkte')

    raws   = np.array(struct.unpack('<' + 'xH' * points, data[:points * 3]), dtype=np.float32)
    levels = raws / 32 - SCALE
    return freqs, levels


def plot(freqs: np.ndarray, levels: np.ndarray, title: str = '') -> plt.Figure:
    fig, ax = plt.subplots(figsize=(13, 5))

    ax.plot(freqs / 1e6, levels, linewidth=0.9, color='#00aaff')
    ax.fill_between(freqs / 1e6, levels, levels.min() - 5, alpha=0.15, color='#00aaff')

    ax.set_xlabel('Frequenz (MHz)')
    ax.set_ylabel('Pegel (dBm)')
    ax.set_title(title or f'TinySA4 Ultra+ — {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}')
    ax.grid(True, which='both', alpha=0.3)
    ax.xaxis.set_minor_locator(ticker.AutoMinorLocator())
    ax.yaxis.set_minor_locator(ticker.AutoMinorLocator())

    peak_idx = np.argmax(levels)
    ax.annotate(
        f'Peak: {levels[peak_idx]:.1f} dBm\n@ {freqs[peak_idx]/1e6:.3f} MHz',
        xy=(freqs[peak_idx] / 1e6, levels[peak_idx]),
        xytext=(12, -35), textcoords='offset points',
        arrowprops=dict(arrowstyle='->', color='red'),
        color='red', fontsize=8,
    )

    plt.tight_layout()
    return fig


def main():
    print('TinySA4 Ultra+ — Sweep & Plot')
    print('=' * 35)

    start = input('Start-Frequenz MHz  [87.5]:  ').strip() or '87.5'
    stop  = input('Stop-Frequenz  MHz  [108]:   ').strip() or '108'
    pts   = input('Punkte              [290]:   ').strip() or '290'

    start_hz = int(float(start) * 1e6)
    stop_hz  = int(float(stop)  * 1e6)
    points   = int(pts)

    print(f'\nVerbinde mit {PORT}...')
    with serial.Serial(PORT, BAUD, timeout=5) as s:
        time.sleep(0.3)
        s.write(b'\r\n')
        time.sleep(0.1)
        s.reset_input_buffer()

        print(f'Starte Sweep {start_hz/1e6:.3f}–{stop_hz/1e6:.3f} MHz, {points} Punkte...')
        freqs, levels = scanraw(s, start_hz, stop_hz, points)

    peak = np.argmax(levels)
    print(f'\nErgebnis: {len(freqs)} Punkte')
    print(f'  Peak: {levels[peak]:.2f} dBm @ {freqs[peak]/1e6:.3f} MHz')
    print(f'  Min:  {levels.min():.2f} dBm @ {freqs[np.argmin(levels)]/1e6:.3f} MHz')

    save = input('\nAls CSV speichern? [j/N]: ').strip().lower()
    if save == 'j':
        fname = f"sweep_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
        np.savetxt(fname, np.column_stack([freqs, levels]),
                   delimiter=',', header='frequency_hz,level_dbm', comments='')
        print(f'Gespeichert: {fname}')

    plot(freqs, levels)
    plt.show()


if __name__ == '__main__':
    main()
