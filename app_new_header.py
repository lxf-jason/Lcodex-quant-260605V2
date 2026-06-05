# -*- coding: utf-8 -*-
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta

from AQuant.config import INITIAL_CAPITAL, DEFAULT_START_DATE
from AQuant.data import DataFetcher, DataCleaner, DataCache
from AQuant.strategy import get_strategy, list_strategies
from AQuant.backtest import BacktestEngine, ReportGenerator
from AQuant.indicators import compute_all
