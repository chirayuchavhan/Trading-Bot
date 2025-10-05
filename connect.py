import sys
import time
import threading
import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import warnings
from datetime import datetime
import ta
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                            QLabel, QLineEdit, QPushButton, QTextEdit, QGroupBox,
                            QFormLayout, QComboBox, QSpinBox, QDoubleSpinBox, QCheckBox)
from PyQt5.QtCore import QThread, pyqtSignal, Qt

warnings.filterwarnings("ignore")

class MT5Helper:
    @staticmethod
    def get_rates(symbol, n, timeframe=mt5.TIMEFRAME_M3):
        utc_from = datetime.now()
        rates = mt5.copy_rates_from(symbol, timeframe, utc_from, n)
        rates_frame = pd.DataFrame(rates)
        rates_frame['time'] = pd.to_datetime(rates_frame['time'], unit='s')
        rates_frame = rates_frame.set_index('time')
        return rates_frame
    
    @staticmethod
    def SMA_strategy(symbol):
        df = MT5Helper.get_rates(symbol, 100)
        df["SMA fast"] = df["close"].rolling(9).mean()
        df["SMA slow"] = df["close"].rolling(21).mean()
        buy_signal = df["SMA fast"].iloc[-1] > df["SMA slow"].iloc[-1]
        sell_signal = df["SMA fast"].iloc[-1] < df["SMA slow"].iloc[-1]
        return buy_signal, sell_signal
    
    @staticmethod
    def place_order(symbol, order_type, lot, custom_sl=None, custom_tp=None, deviation=100):
        price = mt5.symbol_info_tick(symbol).ask if order_type == "buy" else mt5.symbol_info_tick(symbol).bid
        order_type_mt5 = mt5.ORDER_TYPE_BUY if order_type == "buy" else mt5.ORDER_TYPE_SELL
        
        # Define SL and TP 
        if custom_sl is None:
            sl = price - 200 if order_type == "buy" else price + 200
        else:
            sl = price - custom_sl if order_type == "buy" else price + custom_sl
            
        if custom_tp is None:
            tp = price + 400 if order_type == "buy" else price - 400
        else:
            tp = price + custom_tp if order_type == "buy" else price - custom_tp

        request = {
            "action": mt5.TRADE_ACTION_DEAL,
            "symbol": symbol,
            "volume": lot,
            "type": order_type_mt5,
            "price": price,
            "deviation": deviation,
            "sl": sl,
            "tp": tp,
            "type_filling": mt5.ORDER_FILLING_FOK,
            "type_time": mt5.ORDER_TIME_GTC,
        }

        result = mt5.order_send(request)
        return result

class TradingThread(QThread):
    log_update = pyqtSignal(str)
    
    def __init__(self, symbol, lot_size, sl, tp, max_trades):
        super().__init__()
        self.symbol = symbol
        self.lot_size = lot_size
        self.sl = sl
        self.tp = tp
        self.max_trades = max_trades
        self.buy_trades = 0
        self.sell_trades = 0
        self.is_running = True
        
    def run(self):
        self.log_update.emit(f"Trading started for {self.symbol} with lot size {self.lot_size}")
        self.log_update.emit(f"Stop Loss: {self.sl} points, Take Profit: {self.tp} points")
        
        # Initialize MT5 if not already
        if not mt5.initialize():
            self.log_update.emit(f"MT5 initialization failed. Error: {mt5.last_error()}")
            return
            
        while self.is_running and (self.buy_trades < self.max_trades or self.sell_trades < self.max_trades):
            try:
                buy_signal, sell_signal = MT5Helper.SMA_strategy(self.symbol)
                
                # Check if there are no open trades for this symbol
                positions = mt5.positions_get(symbol=self.symbol)
                positions_count = 0 if positions is None else len(positions)
                
                if positions_count == 0:
                    # Execute a buy trade if the buy signal is generated
                    if buy_signal and self.buy_trades < self.max_trades:
                        result = MT5Helper.place_order(self.symbol, "buy", self.lot_size, self.sl, self.tp)
                        if result.retcode == mt5.TRADE_RETCODE_DONE:
                            self.buy_trades += 1
                            self.log_update.emit(f"Buy trade executed. Total Buy Trades: {self.buy_trades}")
                        else:
                            self.log_update.emit(f"Buy order failed. Error code: {result.retcode}")

                    # Execute a sell trade if the sell signal is generated
                    elif sell_signal and self.sell_trades < self.max_trades:
                        result = MT5Helper.place_order(self.symbol, "sell", self.lot_size, self.sl, self.tp)
                        if result.retcode == mt5.TRADE_RETCODE_DONE:
                            self.sell_trades += 1
                            self.log_update.emit(f"Sell trade executed. Total Sell Trades: {self.sell_trades}")
                        else:
                            self.log_update.emit(f"Sell order failed. Error code: {result.retcode}")
                else:
                    self.log_update.emit(f"Positions open: {positions_count}. Waiting for close...")
                
                # Print the current state
                self.log_update.emit(f"Buy Trades: {self.buy_trades}, Sell Trades: {self.sell_trades}")
                
                # Wait for the next check (e.g., 60 seconds)
                for i in range(60):
                    if not self.is_running:
                        break
                    time.sleep(1)
                    
            except Exception as e:
                self.log_update.emit(f"Error in trading loop: {str(e)}")
                time.sleep(5)  # Wait before retrying
        
        self.log_update.emit("Trading stopped")
    
    def stop(self):
        self.is_running = False
        self.log_update.emit("Stopping trading...")

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.setWindowTitle("MT5 Trading Bot")
        self.setGeometry(100, 100, 800, 600)
        
        # Create the central widget and main layout
        central_widget = QWidget()
        main_layout = QVBoxLayout()
        central_widget.setLayout(main_layout)
        self.setCentralWidget(central_widget)
        
        # Create input section
        input_group = QGroupBox("Trading Parameters")
        input_layout = QFormLayout()
        
        # Symbol input
        self.symbol_input = QLineEdit("BTCUSDm")
        input_layout.addRow("Symbol:", self.symbol_input)
        
        # Lot size input
        self.lot_input = QDoubleSpinBox()
        self.lot_input.setRange(0.01, 100.0)
        self.lot_input.setSingleStep(0.01)
        self.lot_input.setValue(0.01)
        input_layout.addRow("Lot Size:", self.lot_input)
        
        # Stop Loss input
        self.sl_input = QSpinBox()
        self.sl_input.setRange(10, 1000)
        self.sl_input.setSingleStep(10)
        self.sl_input.setValue(200)
        input_layout.addRow("SL (points):", self.sl_input)
        
        # Take Profit input
        self.tp_input = QSpinBox()
        self.tp_input.setRange(10, 2000)
        self.tp_input.setSingleStep(10)
        self.tp_input.setValue(400)
        input_layout.addRow("TP (points):", self.tp_input)
        
        # Max trades input
        self.max_trades_input = QSpinBox()
        self.max_trades_input.setRange(1, 10000)
        self.max_trades_input.setValue(1000)
        input_layout.addRow("Max Trades:", self.max_trades_input)
        
        input_group.setLayout(input_layout)
        main_layout.addWidget(input_group)
        
        # Create button section
        button_layout = QHBoxLayout()
        
        self.start_button = QPushButton("Start Trading")
        self.start_button.clicked.connect(self.start_trading)
        button_layout.addWidget(self.start_button)
        
        self.stop_button = QPushButton("Stop Trading")
        self.stop_button.clicked.connect(self.stop_trading)
        self.stop_button.setEnabled(False)
        button_layout.addWidget(self.stop_button)
        
        self.clear_log_button = QPushButton("Clear Log")
        self.clear_log_button.clicked.connect(self.clear_log)
        button_layout.addWidget(self.clear_log_button)
        
        main_layout.addLayout(button_layout)
        
        # Create log section
        log_group = QGroupBox("Trading Log")
        log_layout = QVBoxLayout()
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        log_layout.addWidget(self.log_text)
        
        log_group.setLayout(log_layout)
        main_layout.addWidget(log_group)
        
        # Trading thread
        self.trading_thread = None
        
        # Initialization check
        self.log("Checking MT5 connection...")
        if not mt5.initialize():
            self.log(f"MT5 initialization failed. Error: {mt5.last_error()}")
        else:
            self.log("MT5 connected successfully!")
            self.log(f"MT5 terminal info: {mt5.terminal_info()}")
            self.log(f"MT5 version: {mt5.version()}")
    
    def log(self, message):
        """Add a message to the log with timestamp"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.log_text.append(f"[{timestamp}] {message}")
    
    def start_trading(self):
        symbol = self.symbol_input.text().strip()
        lot_size = self.lot_input.value()
        sl = self.sl_input.value()
        tp = self.tp_input.value()
        max_trades = self.max_trades_input.value()
        
        if not symbol:
            self.log("Error: Symbol cannot be empty!")
            return
        
        # Disable start button and enable stop button
        self.start_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        
        # Disable inputs while trading
        self.symbol_input.setEnabled(False)
        self.lot_input.setEnabled(False)
        self.sl_input.setEnabled(False)
        self.tp_input.setEnabled(False)
        self.max_trades_input.setEnabled(False)
        
        # Create and start trading thread
        self.trading_thread = TradingThread(symbol, lot_size, sl, tp, max_trades)
        self.trading_thread.log_update.connect(self.log)
        self.trading_thread.start()
    
    def stop_trading(self):
        if self.trading_thread and self.trading_thread.isRunning():
            self.trading_thread.stop()
            self.trading_thread.wait()  # Wait for thread to finish
            
        # Enable start button and disable stop button
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        
        # Re-enable inputs
        self.symbol_input.setEnabled(True)
        self.lot_input.setEnabled(True)
        self.sl_input.setEnabled(True)
        self.tp_input.setEnabled(True)
        self.max_trades_input.setEnabled(True)
    
    def clear_log(self):
        self.log_text.clear()
    
    def closeEvent(self, event):
        # Make sure to stop the trading thread when closing the app
        self.stop_trading()
        # Shutdown MT5
        mt5.shutdown()
        event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())