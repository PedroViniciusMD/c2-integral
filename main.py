import multiprocessing

if __name__ == "__main__":
    # Precisa vir antes de importar a interface: no executável, o processo
    # de cálculo reabre este arquivo e deve parar aqui.
    multiprocessing.freeze_support()

    from src.ui.janela import abrir_janela

    abrir_janela()
