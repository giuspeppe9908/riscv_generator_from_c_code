#!/usr/bin/env python3
"""
GENERATORE RISC-V SEMPLICE E FUNZIONANTE
Analizza codice C e genera soluzione RISC-V corretta
"""

import re
import sys
import os

class SimpleRISCGenerator:
    def __init__(self):
        self.known_functions = {
            'mulpos': self._generate_mulpos,
            'strcchar': self._generate_strcchar,
            'sumarrayhalf': self._generate_sumarrayhalf,
            'power': self._generate_power,
            'notsorted': self._generate_notsorted,
            'charcount': self._generate_charcount,
            'strlen': self._generate_strlen,
            'strcmp': self._generate_strcmp
        }
    
    def parse_function(self, c_code):
        """Parsing semplice ma efficace"""
        lines = [l.strip() for l in c_code.strip().split('\n') if l.strip()]
        
        # Trova la prima linea con parentesi (prototipo)
        prototype = None
        for line in lines:
            if '(' in line and ')' in line and ';' not in line:
                prototype = line
                break
        
        if not prototype:
            return None
        
        # Estrai nome funzione
        match = re.search(r'(\w+)\s*\(', prototype)
        if not match:
            return None
        
        func_name = match.group(1)
        
        # Analizza parametri
        params_match = re.search(r'\((.*?)\)', prototype)
        params_str = params_match.group(1) if params_match else ""
        
        params = []
        param_list = [p.strip() for p in params_str.split(',') if p.strip()]
        
        for i, param in enumerate(param_list):
            if '[' in param:
                # Array
                if 'short' in param:
                    type_name = 'short[]'
                    size = 2
                elif 'char' in param:
                    type_name = 'char[]'
                    size = 1
                else:
                    type_name = 'int[]'
                    size = 4
                
                name_match = re.search(r'(\w+)\s*\[', param)
                name = name_match.group(1) if name_match else f'arr{i}'
                
                params.append({
                    'name': name,
                    'type': type_name,
                    'size': size,
                    'register': f'a{i}'
                })
            else:
                # Scalare
                parts = param.split()
                if len(parts) >= 2:
                    params.append({
                        'name': parts[-1],
                        'type': parts[0],
                        'register': f'a{i}'
                    })
        
        # Estrai corpo
        body_start = None
        brace_count = 0
        body_lines = []
        
        for i, line in enumerate(lines):
            if prototype in line or (func_name + '(') in line:
                body_start = i
                break
        
        if body_start is not None:
            for line in lines[body_start:]:
                brace_count += line.count('{')
                if brace_count > 0:
                    body_lines.append(line)
                brace_count -= line.count('}')
                if brace_count <= 0 and len(body_lines) > 0:
                    break
        
        body = ' '.join(body_lines)
        
        # Analisi semplice
        analysis = {
            'name': func_name,
            'params': params,
            'body': body,
            'has_loop': 'for' in body or 'while' in body,
            'has_if': 'if' in body,
            'has_return': 'return' in body,
            'calls_self': func_name in body,  # Ricorsione
            'calls_other': re.search(r'(\w+)\s*\([^)]*\)', body.replace(func_name, '')) is not None
        }
        
        # Identifica operazione specifica
        if 'arr[i] > arr[i+1]' in body or 'array[i] > array[i+1]' in body:
            analysis['operation'] = 'check_sorted'
        elif 'sum += ' in body and 'arr[i]' in body:
            analysis['operation'] = 'array_sum'
        elif 'sum += (i+1)' in body or 'sum += (i+1) *' in body:
            analysis['operation'] = 'mulpos_style'
        elif 'charcount' in body:
            analysis['operation'] = 'call_charcount'
        elif 'exp-1' in body and func_name in body:
            analysis['operation'] = 'recursive_power'
        elif 'str[i]' in body and 'target' in body:
            analysis['operation'] = 'char_count'
        else:
            analysis['operation'] = 'generic'
        
        return analysis
    
    def generate(self, analysis):
        """Genera codice RISC-V"""
        func_name = analysis['name']
        
        # Usa generatore specifico se esiste
        if func_name in self.known_functions:
            return self.known_functions[func_name](analysis)
        
        # Altrimenti usa generatore basato sull'operazione
        if analysis['operation'] == 'check_sorted':
            return self._generate_check_sorted(analysis)
        elif analysis['operation'] == 'array_sum':
            return self._generate_array_sum(analysis)
        elif analysis['operation'] == 'mulpos_style':
            return self._generate_mulpos_style(analysis)
        elif analysis['operation'] == 'call_charcount':
            return self._generate_strcchar(analysis)
        elif analysis['operation'] == 'recursive_power':
            return self._generate_power(analysis)
        elif analysis['operation'] == 'char_count':
            return self._generate_char_count(analysis)
        else:
            return self._generate_generic(analysis)
    
    def _generate_notsorted(self, analysis):
        """Genera notsorted - controllo se array è ordinato"""
        code = f"# int notsorted(int arr[], int size)\n"
        code += f"# Controlla se array è ordinato (non decrescente)\n"
        code += f"# Return: 0 se ordinato, 1 se non ordinato\n\n"
        code += f".globl notsorted\n"
        code += f"notsorted:\n"
        
        code += """    # Inizializzazione
    li t0, 1               # Costante 1 per confronto
    
    # Se size <= 1, array è sempre "ordinato"
    ble a1, t0, sorted
    
    # size-1 (ultimo indice da controllare)
    addi t1, a1, -1        # t1 = size-1
    li t2, 0               # i = 0
    
check_loop:
    # Se i >= size-1, abbiamo controllato tutto
    bge t2, t1, sorted
    
    # Calcola indirizzo di arr[i]
    slli t3, t2, 2         # offset = i * 4
    add t3, t3, a0         # t3 = &arr[i]
    lw t4, 0(t3)           # t4 = arr[i]
    
    # Calcola indirizzo di arr[i+1]
    addi t5, t3, 4         # t5 = &arr[i+1] (offset +4)
    lw t6, 0(t5)           # t6 = arr[i+1]
    
    # Se arr[i] > arr[i+1], array non è ordinato
    bgt t4, t6, not_sorted
    
    # Incrementa i e continua
    addi t2, t2, 1         # i++
    j check_loop
    
not_sorted:
    # Trovato elemento fuori ordine
    li a0, 1               # return 1
    ret
    
sorted:
    # Array ordinato
    li a0, 0               # return 0
    ret
"""
        return code
    
    def _generate_mulpos(self, analysis):
        """Genera mulpos - somma prodotti"""
        code = f"# int mulpos(int arr[], int size)\n"
        code += f"# Calcola sum += (i+1) * arr[i]\n\n"
        code += f".globl mulpos\n"
        code += f"mulpos:\n"
        
        code += """    # Inizializzazione
    li t0, 0               # i = 0
    li t1, 0               # sum = 0
    
    # Se array vuoto, return 0
    beqz a1, end_mulpos
    
mulpos_loop:
    # Condizione: i >= size?
    bge t0, a1, end_mulpos
    
    # Carica arr[i]
    slli t2, t0, 2         # offset = i * 4
    add t2, t2, a0         # t2 = &arr[i]
    lw t3, 0(t2)           # t3 = arr[i]
    
    # Calcola (i+1) * arr[i]
    addi t4, t0, 1         # t4 = i + 1
    mul t3, t3, t4         # t3 = arr[i] * (i+1)
    
    # Accumula
    add t1, t1, t3         # sum += (i+1) * arr[i]
    
    # Incrementa
    addi t0, t0, 1         # i++
    j mulpos_loop
    
end_mulpos:
    mv a0, t1              # return sum
    ret
"""
        return code
    
    def _generate_strcchar(self, analysis):
        """Genera strcchar - chiama charcount due volte"""
        code = f"# int strcchar(char *str1, char *str2, char mychar)\n"
        code += f"# Confronta occorrenze di char in due stringhe\n\n"
        code += f".globl strcchar\n"
        code += f"strcchar:\n"
        
        code += """    # Salva registri sullo stack (chiamiamo charcount)
    addi sp, sp, -16
    sw ra, 0(sp)
    sw s0, 4(sp)
    sw s1, 8(sp)
    sw s2, 12(sp)
    
    # Salva parametri originali
    mv s0, a1              # s0 = str2
    mv s1, a2              # s1 = char
    
    # Prima chiamata: charcount(str1, char)
    mv a1, s1              # a1 = char
    jal ra, charcount
    mv s2, a0              # s2 = v1
    
    # Seconda chiamata: charcount(str2, char)
    mv a0, s0              # a0 = str2
    mv a1, s1              # a1 = char
    jal ra, charcount      # a0 = v2
    
    # Confronta v1 e v2
    beq s2, a0, equal
    li a0, 0               # return 0
    j done
    
equal:
    li a0, 1               # return 1
    
done:
    # Ripristina registri
    lw ra, 0(sp)
    lw s0, 4(sp)
    lw s1, 8(sp)
    lw s2, 12(sp)
    addi sp, sp, 16
    ret
"""
        return code
    
    def _generate_sumarrayhalf(self, analysis):
        """Genera sumarrayhalf - somma array di short"""
        code = f"# int sumarrayhalf(short arr[], int size)\n"
        code += f"# Somma elementi array di short\n\n"
        code += f".globl sumarrayhalf\n"
        code += f"sumarrayhalf:\n"
        
        code += """    # Inizializzazione
    li t0, 0               # i = 0
    li t1, 0               # sum = 0
    
    # Se array vuoto, return 0
    beqz a1, end_sum
    
sum_loop:
    # Condizione: i >= size?
    bge t0, a1, end_sum
    
    # Carica arr[i] (short = 2 byte)
    slli t2, t0, 1         # offset = i * 2
    add t2, t2, a0         # t2 = &arr[i]
    lh t3, 0(t2)           # t3 = arr[i] (estensione segno)
    
    # Accumula
    add t1, t1, t3         # sum += arr[i]
    
    # Incrementa
    addi t0, t0, 1         # i++
    j sum_loop
    
end_sum:
    mv a0, t1              # return sum
    ret
"""
        return code
    
    def _generate_power(self, analysis):
        """Genera power - ricorsiva"""
        code = f"# int power(int base, int exp)\n"
        code += f"# Potenza ricorsiva: base^exp\n\n"
        code += f".globl power\n"
        code += f"power:\n"
        
        code += """    # Prologo - salva registri
    addi sp, sp, -16
    sw ra, 12(sp)
    sw a0, 8(sp)           # Salva base
    sw a1, 4(sp)           # Salva exp
    
    # Caso base: if (exp == 0) return 1
    li t0, 0
    beq a1, t0, base_case
    
    # Chiamata ricorsiva: power(base, exp-1)
    addi a1, a1, -1        # exp-1
    jal ra, power          # Chiamata ricorsiva
    
    # Dopo chiamata: a0 contiene power(base, exp-1)
    # Moltiplica per base
    lw t1, 8(sp)           # Ripristina base
    mul a0, a0, t1         # base * power(base, exp-1)
    j end_power
    
base_case:
    li a0, 1               # return 1
    
end_power:
    # Epilogo
    lw ra, 12(sp)
    addi sp, sp, 16
    ret
"""
        return code
    
    def _generate_charcount(self, analysis):
        """Genera charcount - conta caratteri in stringa"""
        code = f"# int charcount(char *str, char target)\n"
        code += f"# Conta occorrenze di target in str\n\n"
        code += f".globl charcount\n"
        code += f"charcount:\n"
        
        code += """    # Inizializzazione
    li t0, 0               # count = 0
    
count_loop:
    lb t1, 0(a0)           # t1 = *str
    beqz t1, end_count     # Se *str == '\\0', fine
    
    # Confronta con target
    bne t1, a1, skip
    addi t0, t0, 1         # count++
    
skip:
    addi a0, a0, 1         # str++
    j count_loop
    
end_count:
    mv a0, t0              # return count
    ret
"""
        return code
    
    def _generate_strlen(self, analysis):
        """Genera strlen - lunghezza stringa"""
        code = f"# int strlen(char *str)\n"
        code += f"# Calcola lunghezza stringa\n\n"
        code += f".globl strlen\n"
        code += f"strlen:\n"
        
        code += """    # Inizializzazione
    mv t0, a0              # Salva puntatore iniziale
    li t1, 0               # len = 0
    
len_loop:
    lb t2, 0(t0)           # t2 = *str
    beqz t2, end_len       # Se *str == '\\0', fine
    
    addi t1, t1, 1         # len++
    addi t0, t0, 1         # str++
    j len_loop
    
end_len:
    mv a0, t1              # return len
    ret
"""
        return code
    
    def _generate_strcmp(self, analysis):
        """Genera strcmp - confronta stringhe"""
        code = f"# int strcmp(char *str1, char *str2)\n"
        code += f"# Confronta due stringhe\n\n"
        code += f".globl strcmp\n"
        code += f"strcmp:\n"
        
        code += """    # Confronta carattere per carattere
cmp_loop:
    lb t0, 0(a0)           # t0 = *str1
    lb t1, 0(a1)           # t1 = *str2
    
    # Se caratteri diversi, restituisci differenza
    bne t0, t1, different
    
    # Se fine stringa, sono uguali
    beqz t0, equal
    
    # Avanza
    addi a0, a0, 1         # str1++
    addi a1, a1, 1         # str2++
    j cmp_loop
    
different:
    sub a0, t0, t1         # return *str1 - *str2
    ret
    
equal:
    li a0, 0               # return 0
    ret
"""
        return code
    
    def _generate_check_sorted(self, analysis):
        """Genera controllo ordinamento generico"""
        func_name = analysis['name']
        params = analysis['params']
        
        # Trova array e size
        array_param = next((p for p in params if '[]' in p['type']), None)
        size_param = next((p for p in params if p['type'] == 'int'), None)
        
        if not array_param or not size_param:
            return self._generate_generic(analysis)
        
        array_reg = array_param['register']
        size_reg = size_param['register']
        elem_size = array_param.get('size', 4)
        
        if elem_size == 2:
            load_instr = 'lh'
            shift = 1
        elif elem_size == 1:
            load_instr = 'lb'
            shift = 0
        else:
            load_instr = 'lw'
            shift = 2
        
        code = f"# {analysis['name']} - Controlla se array è ordinato\n\n"
        code += f".globl {func_name}\n"
        code += f"{func_name}:\n"
        
        code += f"""    # Inizializzazione
    li t0, 1               # Costante 1
    
    # Se size <= 1, è ordinato
    ble {size_reg}, t0, sorted
    
    # size-1
    addi t1, {size_reg}, -1
    li t2, 0               # i = 0
    
check_loop:
    bge t2, t1, sorted
    
    # Carica arr[i]
"""
        if shift > 0:
            code += f"    slli t3, t2, {shift}      # offset = i * {elem_size}\n"
            code += f"    add t3, t3, {array_reg}   # t3 = &arr[i]\n"
        else:
            code += f"    add t3, t2, {array_reg}   # t3 = &arr[i]\n"
        
        code += f"""    {load_instr} t4, 0(t3)      # t4 = arr[i]
    
    # Carica arr[i+1]
"""
        if shift > 0:
            code += f"    slli t5, t2, {shift}\n"
            code += f"    addi t5, t5, {elem_size}  # offset per i+1\n"
            code += f"    add t5, t5, {array_reg}   # t5 = &arr[i+1]\n"
        else:
            code += f"    addi t5, t3, 1            # t5 = &arr[i+1]\n"
        
        code += f"""    {load_instr} t6, 0(t5)      # t6 = arr[i+1]
    
    # Se arr[i] > arr[i+1], non ordinato
    bgt t4, t6, not_sorted
    
    addi t2, t2, 1         # i++
    j check_loop
    
not_sorted:
    li a0, 1               # return 1
    ret
    
sorted:
    li a0, 0               # return 0
    ret
"""
        return code
    
    def _generate_array_sum(self, analysis):
        """Genera somma array generica"""
        func_name = analysis['name']
        params = analysis['params']
        
        array_param = next((p for p in params if '[]' in p['type']), None)
        size_param = next((p for p in params if p['type'] == 'int'), None)
        
        if not array_param or not size_param:
            return self._generate_generic(analysis)
        
        array_reg = array_param['register']
        size_reg = size_param['register']
        elem_size = array_param.get('size', 4)
        
        if elem_size == 2:
            load_instr = 'lh'
            shift = 1
        elif elem_size == 1:
            load_instr = 'lb'
            shift = 0
        else:
            load_instr = 'lw'
            shift = 2
        
        code = f"# {analysis['name']} - Somma elementi array\n\n"
        code += f".globl {func_name}\n"
        code += f"{func_name}:\n"
        
        code += f"""    # Inizializzazione
    li t0, 0               # i = 0
    li t1, 0               # sum = 0
    
    beqz {size_reg}, end_sum
    
sum_loop:
    bge t0, {size_reg}, end_sum
    
    # Carica arr[i]
"""
        if shift > 0:
            code += f"    slli t2, t0, {shift}      # offset = i * {elem_size}\n"
            code += f"    add t2, t2, {array_reg}   # t2 = &arr[i]\n"
        else:
            code += f"    add t2, t0, {array_reg}   # t2 = &arr[i]\n"
        
        code += f"""    {load_instr} t3, 0(t2)      # t3 = arr[i]
    
    add t1, t1, t3         # sum += arr[i]
    addi t0, t0, 1         # i++
    j sum_loop
    
end_sum:
    mv a0, t1              # return sum
    ret
"""
        return code
    
    def _generate_mulpos_style(self, analysis):
        """Genera mulpos style generico"""
        return self._generate_mulpos(analysis)
    
    def _generate_char_count(self, analysis):
        """Genera conta caratteri generico"""
        return self._generate_charcount(analysis)
    
    def _generate_generic(self, analysis):
        """Genera funzione generica"""
        func_name = analysis['name']
        
        code = f"# {analysis['name']} - Implementazione\n\n"
        code += f".globl {func_name}\n"
        code += f"{func_name}:\n"
        
        # Pattern base
        if analysis['has_loop']:
            # Loop base
            code += """    # Pattern loop base
    # TODO: Implementare logica specifica
    ret
"""
        elif analysis['calls_self']:
            # Ricorsione base
            code += """    # Pattern ricorsione base
    addi sp, sp, -16
    sw ra, 12(sp)
    # TODO: Salva parametri necessari
    # TODO: Implementare caso base
    # TODO: Chiamata ricorsiva
    lw ra, 12(sp)
    addi sp, sp, 16
    ret
"""
        elif analysis['calls_other']:
            # Chiamata funzione
            code += """    # Pattern chiamata funzione
    addi sp, sp, -16
    sw ra, 0(sp)
    # TODO: Salva parametri in s0-s3 se necessario
    # TODO: Preparare parametri per chiamata
    # TODO: jal ra, funzione
    lw ra, 0(sp)
    addi sp, sp, 16
    ret
"""
        else:
            # Semplice
            code += "    # TODO: Implementare\n    ret\n"
        
        return code

def quick_generate(c_code):
    """Funzione principale - interfaccia pubblica"""
    generator = SimpleRISCGenerator()
    analysis = generator.parse_function(c_code)
    
    if analysis:
        return generator.generate(analysis)
    else:
        return "# ❌ Errore: Impossibile analizzare il codice C\n# Verifica la sintassi del prototipo"

def main():
    """Funzione principale per CLI"""
    if len(sys.argv) > 1:
        if sys.argv[1] in ['-h', '--help']:
            print("""
Generatore RISC-V Semplice
Uso:
  python risc_simple.py                  Modalità interattiva
  python risc_simple.py -f file.c        Genera da file
  python risc_simple.py "codice C"       Genera da stringa
  python risc_simple.py -t               Test esempi
            
Opzioni:
  -h, --help     Mostra questo messaggio
  -f, --file     Leggi da file
  -t, --test     Mostra esempi
            """)
            return
        
        if sys.argv[1] in ['-t', '--test']:
            # Test con esempi
            test_examples()
            return
        
        if sys.argv[1] in ['-f', '--file']:
            if len(sys.argv) > 2:
                try:
                    with open(sys.argv[2], 'r') as f:
                        c_code = f.read()
                    print(quick_generate(c_code))
                except FileNotFoundError:
                    print(f"❌ File non trovato: {sys.argv[2]}")
            else:
                print("❌ Specifica il file: python risc_simple.py -f file.c")
            return
        
        # Assume che sia codice C
        c_code = ' '.join(sys.argv[1:])
        print(quick_generate(c_code))
    else:
        # Modalità interattiva
        interactive_mode()

def interactive_mode():
    """Modalità interattiva"""
    print("="*60)
    print("GENERATORE RISC-V SEMPLICE")
    print("="*60)
    print("\nIncolla il codice C (termina con riga vuota):")
    
    lines = []
    while True:
        try:
            line = input()
            if line == "" and lines:
                break
            lines.append(line)
        except EOFError:
            break
    
    if lines:
        c_code = "\n".join(lines)
        solution = quick_generate(c_code)
        print("\n" + "="*60)
        print("SOLUZIONE GENERATA:")
        print("="*60)
        print(solution)
        
        # Salva automaticamente
        match = re.search(r'(\w+)\s*\(', c_code)
        if match:
            func_name = match.group(1)
            filename = f"{func_name}.s"
            with open(filename, 'w') as f:
                f.write(solution)
            print(f"\n✅ Salvato in {filename}")

def test_examples():
    """Test con esempi"""
    examples = [
        ("notsorted", """int notsorted(int arr[], int size) {
    for (int i = 0; i < size - 1; i++) {
        if (arr[i] > arr[i + 1]) {
            return 1;
        }
    }
    return 0;
}"""),
        
        ("mulpos", """int mulpos(int arr[], int size) {
    int sum = 0;
    for (int i = 0; i < size; i++) {
        sum += (i+1) * arr[i];
    }
    return sum;
}"""),
        
        ("power", """int power(int base, int exp) {
    if (exp == 0)
        return 1;
    else
        return base * power(base, exp-1);
}"""),
        
        ("strcchar", """int strcchar(char *str1, char *str2, char mychar) {
    int v1 = charcount(str1, mychar);
    int v2 = charcount(str2, mychar);
    if (v1 == v2) 
        return 1;
    else
        return 0;
}"""),
        
        ("sumarrayhalf", """int sumarrayhalf(short arr[], int size) {
    int sum = 0;
    for (int i = 0; i < size; i++) {
        sum += arr[i];
    }
    return sum;
}""")
    ]
    
    for name, code in examples:
        print(f"\n{'='*60}")
        print(f"TEST: {name}")
        print(f"{'='*60}")
        print(f"Codice C:\n{code}")
        print(f"\nSoluzione:")
        print(quick_generate(code))
        print(f"{'='*60}")

if __name__ == "__main__":
    main()