import time
import threading
import RPi.GPIO as GPIO

M1_VERDE = 17
M1_AMARELO = 18
M1_VERMELHO = 23
M1_BTN_PRINCIPAL = 1
M1_BTN_CRUZAMENTO = 12

M2_BIT0 = 24
M2_BIT1 = 8
M2_BIT2 = 7
M2_BTN_PRINCIPAL = 25
M2_BTN_CRUZAMENTO = 22

DEBOUNCE_TIME = 0.2 
flag_pedestre_m1 = False
flag_pedestre_m2_principal = False
flag_pedestre_m2_cruzamento = False
def setup_gpio():
    GPIO.setmode(GPIO.BCM)
    GPIO.setwarnings(False)
    GPIO.setup([M1_VERDE, M1_AMARELO, M1_VERMELHO], GPIO.OUT, initial=GPIO.LOW)
    GPIO.setup([M2_BIT0, M2_BIT1, M2_BIT2], GPIO.OUT, initial=GPIO.LOW)
    botoes = [M1_BTN_PRINCIPAL, M1_BTN_CRUZAMENTO, M2_BTN_PRINCIPAL, M2_BTN_CRUZAMENTO]
    GPIO.setup(botoes, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
def monitor_botoes():
    global flag_pedestre_m1, flag_pedestre_m2_principal, flag_pedestre_m2_cruzamento
    print("[SISTEMA] Monitor de botões (Polling) iniciado.")
    
    ultimo_clique_m1 = 0
    ultimo_clique_m2_p = 0
    ultimo_clique_m2_c = 0

    while True:
        agora = time.time()
        if GPIO.input(M1_BTN_PRINCIPAL) == GPIO.HIGH or GPIO.input(M1_BTN_CRUZAMENTO) == GPIO.HIGH:
            if (agora - ultimo_clique_m1) > DEBOUNCE_TIME:
                print("\n[EVENTO] Botão de Pedestre (Modelo 1) detectado!")
                flag_pedestre_m1 = True
                ultimo_clique_m1 = agora
        if GPIO.input(M2_BTN_PRINCIPAL) == GPIO.HIGH:
            if (agora - ultimo_clique_m2_p) > DEBOUNCE_TIME:
                print("\n[EVENTO] Botão de Pedestre Principal (Modelo 2) detectado!")
                flag_pedestre_m2_principal = True
                ultimo_clique_m2_p = agora
        if GPIO.input(M2_BTN_CRUZAMENTO) == GPIO.HIGH:
            if (agora - ultimo_clique_m2_c) > DEBOUNCE_TIME:
                print("\n[EVENTO] Botão de Pedestre Cruzamento (Modelo 2) detectado!")
                flag_pedestre_m2_cruzamento = True
                ultimo_clique_m2_c = agora
        time.sleep(0.05)
def rodar_modelo_1():
    global flag_pedestre_m1
    print("Máquina de Estados do Modelo 1 iniciada.")
    
    while True:
        # --- ESTADO: VERDE ---
        GPIO.output(M1_VERDE, GPIO.HIGH)
        GPIO.output(M1_AMARELO, GPIO.LOW)
        GPIO.output(M1_VERMELHO, GPIO.LOW)
        tempo_inicio = time.time()
        while (time.time() - tempo_inicio) < 10.0:
            tempo_decorrido = time.time() - tempo_inicio
            if flag_pedestre_m1 and tempo_decorrido >= 5.0:
                print("[M1] Tempo mínimo de 5s atingido. Mudando para amarelo!")
                break
            time.sleep(0.1) 
        flag_pedestre_m1 = False 
        # --- ESTADO: AMARELO ---
        GPIO.output(M1_VERDE, GPIO.LOW)
        GPIO.output(M1_AMARELO, GPIO.HIGH)
        time.sleep(2.0) 
        # --- ESTADO: VERMELHO ---
        GPIO.output(M1_AMARELO, GPIO.LOW)
        GPIO.output(M1_VERMELHO, GPIO.HIGH)
        time.sleep(10.0)
def envia_bits_modelo_2(codigo):
    GPIO.output(M2_BIT0, codigo & 0x01)
    GPIO.output(M2_BIT1, (codigo >> 1) & 0x01)
    GPIO.output(M2_BIT2, (codigo >> 2) & 0x01)

def rodar_modelo_2():
    global flag_pedestre_m2_principal, flag_pedestre_m2_cruzamento
    print("Máquina de Estados do Modelo 2 iniciada.")
    
    while True:
        # --- ESTADO 1: Verde Principal (Mín: 10s, Máx: 20s) ---
        envia_bits_modelo_2(1)
        tempo_inicio = time.time()
        
        while (time.time() - tempo_inicio) < 20.0:
            tempo_decorrido = time.time() - tempo_inicio
            if flag_pedestre_m2_principal and tempo_decorrido >= 10.0:
                print("[M2] Antecipando fim do Verde Principal (Solicitação de Pedestre)!")
                break
            time.sleep(0.1) 
        flag_pedestre_m2_principal = False 
        # --- ESTADO 2: Amarelo Principal (2s) ---
        envia_bits_modelo_2(2)
        time.sleep(2.0)
        # --- ESTADO 4: Vermelho Total (2s) ---
        envia_bits_modelo_2(4)
        time.sleep(2.0)
        # --- ESTADO 5: Verde Cruzamento (Mín: 5s, Máx: 10s) ---
        envia_bits_modelo_2(5)
        tempo_inicio = time.time()
        
        while (time.time() - tempo_inicio) < 10.0:
            tempo_decorrido = time.time() - tempo_inicio
            if flag_pedestre_m2_cruzamento and tempo_decorrido >= 5.0:
                print("[M2] Antecipando fim do Verde Cruzamento (Solicitação de Pedestre)!")
                break
            time.sleep(0.1)
            
        flag_pedestre_m2_cruzamento = False
        # --- ESTADO 6: Amarelo Cruzamento (2s) ---
        envia_bits_modelo_2(6)
        time.sleep(2.0)
        # --- ESTADO 4: Vermelho Total (2s) ---
        envia_bits_modelo_2(4)
        time.sleep(2.0)
if __name__ == '__main__':
    try:
        setup_gpio()
        t_botoes = threading.Thread(target=monitor_botoes, daemon=True)
        t1 = threading.Thread(target=rodar_modelo_1, daemon=True)
        t2 = threading.Thread(target=rodar_modelo_2, daemon=True)
        
        t_botoes.start()
        t1.start()
        t2.start()
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n[SISTEMA] Interrupção de teclado detectada. Encerrando...")
    finally:
        GPIO.cleanup()
        print("[SISTEMA] Pinos da GPIO liberados com sucesso. Até logo!")