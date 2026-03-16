import serial
import time


PORT = '/dev/ttyACM0'
BAUD = 115200


def send_command(s: serial.Serial, cmd: str, wait: float = 0.3) -> str:
    s.reset_input_buffer()
    s.write((cmd + '\r\n').encode())
    time.sleep(wait)
    response = s.read(s.in_waiting).decode(errors='replace')
    # Eingabe-Echo und Prompt entfernen
    lines = response.replace('\r', '').split('\n')
    lines = [l for l in lines if l and l != cmd and l != 'ch>']
    return '\n'.join(lines)


def main():
    print(f"Verbinde mit TinySA auf {PORT}...")
    with serial.Serial(PORT, BAUD, timeout=2) as s:
        time.sleep(0.5)
        s.write(b'\r\n')
        time.sleep(0.1)
        s.reset_input_buffer()

        print("Verbunden! Befehle eingeben (z.B. 'version', 'info', 'freq', 'help')")
        print("'quit' zum Beenden\n")

        while True:
            try:
                cmd = input('> ').strip()
            except (KeyboardInterrupt, EOFError):
                break

            if cmd.lower() == 'quit':
                break
            if not cmd:
                continue

            response = send_command(s, cmd)
            print(response)


if __name__ == '__main__':
    main()
