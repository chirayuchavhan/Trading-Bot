import MetaTrader5 as mt5
import pandas as pd
import numpy as np
import warnings
from datetime import datetime
import ta
import time
import tkinter as tk
from tkinter import ttk, scrolledtext
from tkinter import messagebox
import threading
import json
import os
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib
matplotlib.use("TkAgg")

class MT5TradingApp:
    def __init__(self, root):
        self.root = root
        self.root.title("MT5 Trading Bot")
        self.root.geometry("1200x800")
        self.root.configure(bg="#f5f5f5")
        
        # Set theme colors (Upstox-like)
        self.primary_color = "#F86A04"  # Orange
        self.secondary_color = "#1F2937"  # Dark blue
        self.bg_color = "#f5f5f5"  # Light gray
        self.text_color = "#000000"  # Dark gray
        self.success_color = "#10B981"  # Green
        self.danger_color = "#EF4444"  # Red
        
        # Trading variables
        self.running = False
        self.buy_trades = 0
        self.sell_trades = 0
        self.max_trades = 1000
        self.thread = None
        
        # Create styles
        self.create_styles()
        
        # Create main frames
        self.create_header_frame()
        self.create_main_content()
        
        # Load saved config if exists
        self.load_config()
        
        # Initialize MT5 connection status
        self.check_mt5_connection()
    
    def create_styles(self):
        # Configure ttk styles
        style = ttk.Style()
        style.configure("TFrame", background=self.bg_color)
        style.configure("Header.TFrame", background=self.secondary_color)
        style.configure("TLabel", background=self.bg_color, foreground=self.text_color, font=("black", 10 ))
        style.configure("Header.TLabel", background=self.secondary_color, foreground="white", font=("black", 12, "bold"))
        style.configure("Title.TLabel", background=self.bg_color, foreground=self.secondary_color, font=("black", 14, "bold"))
        
        # Button styles
        style.configure("TButton", background=self.primary_color, foreground="black", font=("black", 10, "bold"))
        style.configure("Success.TButton", background=self.success_color, foreground="black", font=("black", 10, "bold"))
        style.configure("Danger.TButton", background=self.danger_color, foreground="black", font=("black", 10, "bold"))
        
        # Entry styles
        style.configure("TEntry", foreground=self.text_color, font=("black", 10))
    
    def create_header_frame(self):
        # Header with logo and status
        self.header_frame = ttk.Frame(self.root, style="Header.TFrame")
        self.header_frame.pack(fill=tk.X, padx=0, pady=0)
        
        # App title
        app_title = ttk.Label(self.header_frame, text="MT5 Trading Bot", style="Header.TLabel")
        app_title.pack(side=tk.LEFT, padx=20, pady=15)
        
        # Connection status
        self.connection_frame = ttk.Frame(self.header_frame, style="Header.TFrame")
        self.connection_frame.pack(side=tk.RIGHT, padx=20, pady=15)
        
        self.connection_status_label = ttk.Label(self.connection_frame, text="MT5 Status:", style="Header.TLabel")
        self.connection_status_label.pack(side=tk.LEFT, padx=(0, 10))
        
        self.connection_status = ttk.Label(self.connection_frame, text="Disconnected", style="Header.TLabel", foreground=self.danger_color)
        self.connection_status.pack(side=tk.LEFT)
    
    def create_main_content(self):
        # Main content area
        self.content_frame = ttk.Frame(self.root)
        self.content_frame.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
        
        # Left panel for inputs
        self.left_panel = ttk.Frame(self.content_frame)
        self.left_panel.pack(side=tk.LEFT, fill=tk.BOTH, padx=(0, 10), expand=True)
        
        # Right panel for chart and logs
        self.right_panel = ttk.Frame(self.content_frame)
        self.right_panel.pack(side=tk.RIGHT, fill=tk.BOTH, padx=(10, 0), expand=True)
        
        # Create input panel
        self.create_input_panel()
        
        # Create chart area
        self.create_chart_area()
        
        # Create log area
        self.create_log_area()
    
    def create_input_panel(self):
        # Settings section
        settings_frame = ttk.LabelFrame(self.left_panel, text="Trading Settings", padding=15)
        settings_frame.pack(fill=tk.X, pady=(0, 15))
        
        # Symbol input
        symbol_frame = ttk.Frame(settings_frame)
        symbol_frame.pack(fill=tk.X, pady=5)
        
        symbol_label = ttk.Label(symbol_frame, text="Symbol:")
        symbol_label.pack(side=tk.LEFT)
        
        self.symbol_var = tk.StringVar(value="BTCUSDm")
        self.symbol_entry = ttk.Entry(symbol_frame, textvariable=self.symbol_var, width=20)
        self.symbol_entry.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(10, 0))
        
        # Lot size input
        lot_frame = ttk.Frame(settings_frame)
        lot_frame.pack(fill=tk.X, pady=5)
        
        lot_label = ttk.Label(lot_frame, text="Lot Size:")
        lot_label.pack(side=tk.LEFT)
        
        self.lot_var = tk.StringVar(value="0.01")
        self.lot_entry = ttk.Entry(lot_frame, textvariable=self.lot_var, width=20)
        self.lot_entry.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(10, 0))
        
        # Stop Loss input
        sl_frame = ttk.Frame(settings_frame)
        sl_frame.pack(fill=tk.X, pady=5)
        
        sl_label = ttk.Label(sl_frame, text="Stop Loss (points):")
        sl_label.pack(side=tk.LEFT)
        
        self.sl_var = tk.StringVar(value="200")
        self.sl_entry = ttk.Entry(sl_frame, textvariable=self.sl_var, width=20)
        self.sl_entry.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(10, 0))
        
        # Take Profit input
        tp_frame = ttk.Frame(settings_frame)
        tp_frame.pack(fill=tk.X, pady=5)
        
        tp_label = ttk.Label(tp_frame, text="Take Profit (points):")
        tp_label.pack(side=tk.LEFT)
        
        self.tp_var = tk.StringVar(value="400")
        self.tp_entry = ttk.Entry(tp_frame, textvariable=self.tp_var, width=20)
        self.tp_entry.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(10, 0))
        
        # Max trades input
        max_trades_frame = ttk.Frame(settings_frame)
        max_trades_frame.pack(fill=tk.X, pady=5)
        
        max_trades_label = ttk.Label(max_trades_frame, text="Max Trades:")
        max_trades_label.pack(side=tk.LEFT)
        
        self.max_trades_var = tk.StringVar(value="1000")
        self.max_trades_entry = ttk.Entry(max_trades_frame, textvariable=self.max_trades_var, width=20)
        self.max_trades_entry.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(10, 0))
        
        # Timeframe selection
        timeframe_frame = ttk.Frame(settings_frame)
        timeframe_frame.pack(fill=tk.X, pady=5)
        
        timeframe_label = ttk.Label(timeframe_frame, text="Timeframe:")
        timeframe_label.pack(side=tk.LEFT)
        
        self.timeframe_var = tk.StringVar(value="M3")
        timeframe_options = ["M1", "M3", "M5", "M15", "M30", "H1", "H4", "D1"]
        timeframe_menu = ttk.Combobox(timeframe_frame, textvariable=self.timeframe_var, values=timeframe_options, state="readonly")
        timeframe_menu.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(10, 0))
        
        # Strategy Parameters
        strategy_frame = ttk.LabelFrame(self.left_panel, text="Strategy Parameters", padding=15)
        strategy_frame.pack(fill=tk.X, pady=(0, 15))
        
        # Fast SMA input
        fast_sma_frame = ttk.Frame(strategy_frame)
        fast_sma_frame.pack(fill=tk.X, pady=5)
        
        fast_sma_label = ttk.Label(fast_sma_frame, text="Fast SMA Period:")
        fast_sma_label.pack(side=tk.LEFT)
        
        self.fast_sma_var = tk.StringVar(value="9")
        self.fast_sma_entry = ttk.Entry(fast_sma_frame, textvariable=self.fast_sma_var, width=20)
        self.fast_sma_entry.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(10, 0))
        
        # Slow SMA input
        slow_sma_frame = ttk.Frame(strategy_frame)
        slow_sma_frame.pack(fill=tk.X, pady=5)
        
        slow_sma_label = ttk.Label(slow_sma_frame, text="Slow SMA Period:")
        slow_sma_label.pack(side=tk.LEFT)
        
        self.slow_sma_var = tk.StringVar(value="21")
        self.slow_sma_entry = ttk.Entry(slow_sma_frame, textvariable=self.slow_sma_var, width=20)
        self.slow_sma_entry.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(10, 0))
        
        # Action buttons
        buttons_frame = ttk.Frame(self.left_panel)
        buttons_frame.pack(fill=tk.X, pady=10)
        
        self.start_button = ttk.Button(buttons_frame, text="Start Trading", command=self.start_trading, style="Success.TButton")
        self.start_button.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        
        self.stop_button = ttk.Button(buttons_frame, text="Stop Trading", command=self.stop_trading, style="Danger.TButton", state=tk.DISABLED)
        self.stop_button.pack(side=tk.RIGHT, fill=tk.X, expand=True, padx=(5, 0))
        
        # Save config button
        self.save_button = ttk.Button(self.left_panel, text="Save Configuration", command=self.save_config)
        self.save_button.pack(fill=tk.X, pady=5)
    
    def create_chart_area(self):
        # Chart area
        chart_frame = ttk.LabelFrame(self.right_panel, text="Chart", padding=10)
        chart_frame.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # Create matplotlib figure
        self.fig = plt.Figure(figsize=(5, 4), dpi=100)
        self.ax = self.fig.add_subplot(111)
        
        # Create canvas to hold the figure
        self.canvas = FigureCanvasTkAgg(self.fig, master=chart_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # Initial empty chart
        self.ax.set_title("Price Chart with SMA")
        self.ax.set_xlabel("Date")
        self.ax.set_ylabel("Price")
        self.ax.grid(True)
        self.canvas.draw()
    
    def create_log_area(self):
        # Log area
        log_frame = ttk.LabelFrame(self.right_panel, text="Trading Log", padding=10)
        log_frame.pack(fill=tk.BOTH, expand=True)
        
        # Scrolled text widget for logs
        self.log_text = scrolledtext.ScrolledText(log_frame, wrap=tk.WORD, height=10)
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.config(state=tk.DISABLED)
    
    def check_mt5_connection(self):
        """Check if MT5 is connected and update status"""
        if mt5.initialize():
            self.connection_status.config(text="Connected", foreground=self.success_color)
            self.log_message("Connected to MetaTrader 5")
            return True
        else:
            self.connection_status.config(text="Disconnected", foreground=self.danger_color)
            self.log_message("Failed to connect to MetaTrader 5", error=True)
            return False
    
    def log_message(self, message, error=False):
        """Add message to log with timestamp"""
        self.log_text.config(state=tk.NORMAL)
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        # Format based on message type
        if error:
            self.log_text.insert(tk.END, f"{timestamp} [ERROR] {message}\n", "error")
            self.log_text.tag_config("error", foreground=self.danger_color)
        else:
            self.log_text.insert(tk.END, f"{timestamp} [INFO] {message}\n")
        
        # Auto-scroll to the end
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def update_chart(self, df):
        """Update chart with new data"""
        try:
            self.ax.clear()
            
            # Plot price and SMAs
            self.ax.plot(df.index, df['close'], label='Price', color='black')
            self.ax.plot(df.index, df['SMA fast'], label=f'SMA {self.fast_sma_var.get()}', color='blue')
            self.ax.plot(df.index, df['SMA slow'], label=f'SMA {self.slow_sma_var.get()}', color='red')
            
            # Format the chart
            self.ax.set_title(f"{self.symbol_var.get()} - {self.timeframe_var.get()}")
            self.ax.set_xlabel("Date")
            self.ax.set_ylabel("Price")
            self.ax.legend()
            self.ax.grid(True)
            
            # Format date labels
            self.fig.autofmt_xdate()
            
            # Redraw the canvas
            self.canvas.draw()
        except Exception as e:
            self.log_message(f"Error updating chart: {str(e)}", error=True)
    
    def get_timeframe_constant(self, timeframe_str):
        """Convert timeframe string to MT5 constant"""
        timeframe_map = {
            "M1": mt5.TIMEFRAME_M1,
            "M3": mt5.TIMEFRAME_M3,
            "M5": mt5.TIMEFRAME_M5,
            "M15": mt5.TIMEFRAME_M15,
            "M30": mt5.TIMEFRAME_M30,
            "H1": mt5.TIMEFRAME_H1,
            "H4": mt5.TIMEFRAME_H4,
            "D1": mt5.TIMEFRAME_D1
        }
        return timeframe_map.get(timeframe_str, mt5.TIMEFRAME_M3)
    
    def get_rates(self, symbol, n, timeframe_str):
        """Get market data from MT5"""
        timeframe = self.get_timeframe_constant(timeframe_str)
        utc_from = datetime.now()
        rates = mt5.copy_rates_from(symbol, timeframe, utc_from, n)
        
        if rates is not None and len(rates) > 0:
            rates_frame = pd.DataFrame(rates)
            rates_frame['time'] = pd.to_datetime(rates_frame['time'], unit='s')
            rates_frame = rates_frame.set_index('time')
            return rates_frame
        else:
            self.log_message(f"Error: No data returned for {symbol}", error=True)
            return None
    
    def calculate_sma_strategy(self, symbol):
        """Calculate SMA strategy with user-defined parameters"""
        try:
            df = self.get_rates(symbol, 100, self.timeframe_var.get())
            if df is None:
                return False, False, None
            
            fast_period = int(self.fast_sma_var.get())
            slow_period = int(self.slow_sma_var.get())
            
            df["SMA fast"] = df["close"].rolling(fast_period).mean()
            df["SMA slow"] = df["close"].rolling(slow_period).mean()
            
            buy_signal = df["SMA fast"].iloc[-1] > df["SMA slow"].iloc[-1]
            sell_signal = df["SMA fast"].iloc[-1] < df["SMA slow"].iloc[-1]
            
            # Update the chart (do this in the main thread)
            self.root.after(0, lambda: self.update_chart(df))
            
            return buy_signal, sell_signal, df
        except Exception as e:
            self.log_message(f"Error calculating strategy: {str(e)}", error=True)
            return False, False, None
    
    def place_order(self, order_type):
        """Place an order in MT5"""
        symbol = self.symbol_var.get()
        lot = float(self.lot_var.get())
        sl_points = float(self.sl_var.get())
        tp_points = float(self.tp_var.get())
        
        try:
            price = mt5.symbol_info_tick(symbol).ask if order_type == "buy" else mt5.symbol_info_tick(symbol).bid
            order_type_mt5 = mt5.ORDER_TYPE_BUY if order_type == "buy" else mt5.ORDER_TYPE_SELL
            
            # Calculate SL and TP based on points
            if order_type == "buy":
                sl = price - sl_points * mt5.symbol_info(symbol).point
                tp = price + tp_points * mt5.symbol_info(symbol).point
            else:
                sl = price + sl_points * mt5.symbol_info(symbol).point
                tp = price - tp_points * mt5.symbol_info(symbol).point
            
            request = {
                "action": mt5.TRADE_ACTION_DEAL,
                "symbol": symbol,
                "volume": lot,
                "type": order_type_mt5,
                "price": price,
                "deviation": 100,
                "sl": sl,
                "tp": tp,
                "type_filling": mt5.ORDER_FILLING_FOK,
                "type_time": mt5.ORDER_TIME_GTC,
            }
            
            result = mt5.order_send(request)
            
            if result.retcode == mt5.TRADE_RETCODE_DONE:
                self.log_message(f"{order_type.upper()} trade executed at {price}. SL: {sl}, TP: {tp}")
                return True
            else:
                self.log_message(f"Order error: {result.comment}", error=True)
                return False
        except Exception as e:
            self.log_message(f"Error placing order: {str(e)}", error=True)
            return False
    
    def trading_loop(self):
        """Main trading loop running in a separate thread"""
        self.log_message(f"Starting trading bot with {self.symbol_var.get()} on {self.timeframe_var.get()} timeframe")
        self.log_message(f"Strategy: SMA {self.fast_sma_var.get()} vs SMA {self.slow_sma_var.get()}")
        
        self.buy_trades = 0
        self.sell_trades = 0
        max_trades = int(self.max_trades_var.get())
        
        while self.running and (self.buy_trades < max_trades or self.sell_trades < max_trades):
            try:
                symbol = self.symbol_var.get()
                buy_signal, sell_signal, _ = self.calculate_sma_strategy(symbol)
                
                # Check if there are no open trades for this symbol
                positions = mt5.positions_get(symbol=symbol)
                
                if positions is None or len(positions) == 0:
                    # Execute a buy trade if the buy signal is generated
                    if buy_signal and self.buy_trades < max_trades:
                        if self.place_order("buy"):
                            self.buy_trades += 1
                            self.log_message(f"Buy trade executed. Total Buy Trades: {self.buy_trades}")
                    
                    # Execute a sell trade if the sell signal is generated
                    elif sell_signal and self.sell_trades < max_trades:
                        if self.place_order("sell"):
                            self.sell_trades += 1
                            self.log_message(f"Sell trade executed. Total Sell Trades: {self.sell_trades}")
                
                # Update status in the main thread
                self.root.after(0, lambda: self.update_status())
                
                # Wait before the next check (e.g., 10 seconds)
                time.sleep(10)
                
            except Exception as e:
                self.log_message(f"Error in trading loop: {str(e)}", error=True)
                time.sleep(5)  # Shorter wait on error
        
        # If we exit the loop because running was set to False
        if not self.running:
            self.log_message("Trading bot stopped by user")
        else:
            self.log_message("Trading bot reached maximum trade count")
        
        # Re-enable the start button in the main thread
        self.root.after(0, lambda: self.reset_ui_after_stop())
    
    def update_status(self):
        """Update status information in the UI"""
        # This method is called from the main thread
        status_text = f"Buy Trades: {self.buy_trades}, Sell Trades: {self.sell_trades}"
        self.log_message(status_text)
    
    def start_trading(self):
        """Start the trading bot"""
        if not self.check_mt5_connection():
            messagebox.showerror("Connection Error", "Cannot connect to MetaTrader 5. Please check if it's running.")
            return
        
        # Validate inputs
        try:
            symbol = self.symbol_var.get()
            float(self.lot_var.get())
            float(self.sl_var.get())
            float(self.tp_var.get())
            int(self.max_trades_var.get())
            int(self.fast_sma_var.get())
            int(self.slow_sma_var.get())
        except ValueError:
            messagebox.showerror("Input Error", "Please check your inputs. All values must be numbers.")
            return
        
        # Check if symbol exists
        if not mt5.symbol_select(symbol, True):
            self.log_message(f"Symbol {symbol} not found or not selected", error=True)
            messagebox.showerror("Symbol Error", f"Symbol {symbol} not found or cannot be selected.")
            return
        
        # Disable start button, enable stop button
        self.start_button.config(state=tk.DISABLED)
        self.stop_button.config(state=tk.NORMAL)
        
        # Start trading in a separate thread
        self.running = True
        self.thread = threading.Thread(target=self.trading_loop)
        self.thread.daemon = True
        self.thread.start()
    
    def stop_trading(self):
        """Stop the trading bot"""
        self.running = False
        self.log_message("Stopping trading bot...")
        self.stop_button.config(state=tk.DISABLED)
        
        # Wait for thread to finish in a separate thread to prevent UI freezing
        threading.Thread(target=self.wait_for_thread_completion).start()
    
    def wait_for_thread_completion(self):
        """Wait for trading thread to complete"""
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=5.0)  # Wait up to 5 seconds
        
        # Update UI in main thread
        self.root.after(0, self.reset_ui_after_stop)
    
    def reset_ui_after_stop(self):
        """Reset UI after trading is stopped"""
        self.start_button.config(state=tk.NORMAL)
        self.stop_button.config(state=tk.DISABLED)
    
    def save_config(self):
        """Save current configuration to a JSON file"""
        config = {
            "symbol": self.symbol_var.get(),
            "lot_size": self.lot_var.get(),
            "stop_loss": self.sl_var.get(),
            "take_profit": self.tp_var.get(),
            "max_trades": self.max_trades_var.get(),
            "timeframe": self.timeframe_var.get(),
            "fast_sma": self.fast_sma_var.get(),
            "slow_sma": self.slow_sma_var.get()
        }
        
        try:
            with open("mt5_bot_config.json", "w") as f:
                json.dump(config, f, indent=4)
            
            self.log_message("Configuration saved successfully")
        except Exception as e:
            self.log_message(f"Error saving configuration: {str(e)}", error=True)
    
    def load_config(self):
        """Load configuration from a JSON file if it exists"""
        try:
            if os.path.exists("mt5_bot_config.json"):
                with open("mt5_bot_config.json", "r") as f:
                    config = json.load(f)
                
                self.symbol_var.set(config.get("symbol", "BTCUSDm"))
                self.lot_var.set(config.get("lot_size", "0.01"))
                self.sl_var.set(config.get("stop_loss", "200"))
                self.tp_var.set(config.get("take_profit", "400"))
                self.max_trades_var.set(config.get("max_trades", "1000"))
                self.timeframe_var.set(config.get("timeframe", "M3"))
                self.fast_sma_var.set(config.get("fast_sma", "9"))
                self.slow_sma_var.set(config.get("slow_sma", "21"))
                
                self.log_message("Configuration loaded from file")
        except Exception as e:
            self.log_message(f"Error loading configuration: {str(e)}", error=True)


# Entry point
if __name__ == "__main__":
    # Set warnings to be ignored
    warnings.filterwarnings("ignore")
    
    # Initialize MetaTrader 5
    mt5.initialize()
    
    # Create and run the application
    root = tk.Tk()
    app = MT5TradingApp(root)
    root.mainloop()
    
    # Shutdown MetaTrader 5 when the application is closed
    mt5.shutdown()