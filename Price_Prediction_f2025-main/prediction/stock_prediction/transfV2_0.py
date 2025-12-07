import torch.nn as nn
import torch
import math
from torch.nn import TransformerEncoderLayer, TransformerEncoder
import time
import numpy as np
import pandas as pd
from typing import List
from prediction import decrypt, AWS_ACCESS_KEY, SECRET_ACCESS_KEY

class PositionalEncoding(nn.Module):

    def __init__(self, d_model, dropout_p=0.1, max_len=5000):
        super().__init__()
        self.dropout = nn.Dropout(dropout_p)
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model))
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        pe = pe.unsqueeze(0).transpose(0, 1)
        self.register_buffer('pe', pe)

    def forward(self, x):
        return self.dropout(x + self.pe[:x.size(0), :])

class TransformerV2(nn.Module):
    def __init__(self, feature_size=200, num_heads=10, dropout=0.1, num_layers=2, num_encoder=1):
        # feautre_size equals to embedding dimension (d_model)
        super().__init__()
        self.model_type = 'Transformer'
        self.num_encoder = num_encoder

        self.src_mask = None
        self.pos_encoder = PositionalEncoding(feature_size)
        
        # Apply nhead multi-head attention
        # d_key, d_query, d_value = d_model // n_head
        self.encoder_layer = TransformerEncoderLayer(d_model=feature_size, nhead=num_heads, dropout=dropout)
        
        # Use num_layers encoders
        self.transformer_encoder = TransformerEncoder(self.encoder_layer, num_layers=num_layers)
        
        # For simple time-series prediction, decoder just uses FC layer
        self.decoder = nn.Linear(feature_size, 1)
        self._init_weights()

    def _init_weights(self):
        init_range = 0.1
        self.decoder.bias.data.zero_()
        self.decoder.weight.data.uniform_(-init_range, init_range)

    def forward(self, src):
        if self.src_mask is None or self.src_mask.size(0) != len(src):
            device = src.device
            mask = self._generate_square_subsequent_mask(len(src)).to(device)
            self.src_mask = mask

        output = self.pos_encoder(src)
        for _ in range(self.num_encoder):
            output = self.transformer_encoder(output, self.src_mask)

        output = self.decoder(output)
        return output

    def _generate_square_subsequent_mask(self, size):
        mask = torch.tril(torch.ones(size, size) == 1) # Lower Triangular matrix
        mask = mask.float()
        mask = mask.masked_fill(mask == 0, float('-inf')) # Convert zeros to -inf
        mask = mask.masked_fill(mask == 1, float(0.0)) # Convert ones to 0
        return mask

class Trainer:
    def __init__(self, model: torch.nn, batch_size, lr, criterion, scheduler_stepsize, scheduler_gamma, N_EPOCHS, input_window):
        self.model = model
        self.batch_size = batch_size
        self.optimizer = torch.optim.AdamW(model.parameters(), lr=lr)
        self.criterion = criterion
        self.scheduler = torch.optim.lr_scheduler.StepLR(self.optimizer, scheduler_stepsize, gamma=scheduler_gamma)
        self.N_EPOCHS = N_EPOCHS
        self.input_window = input_window

    def get_batch(self, source, i, batch_size):
        seq_len = min(batch_size, len(source) - 1 - i)
        data = source[i:i+seq_len]
        data_in = torch.stack(torch.stack([item[0] for item in data]).chunk(self.input_window, 1))
        target = torch.stack(torch.stack([item[1] for item in data]).chunk(self.input_window, 1))
        return data_in, target
    
    def evaluate(self, data_source):
        self.model.eval() # Turn on the evaluation mode
        total_loss = 0.
        eval_batch_size = 1000
        with torch.no_grad():
            for i in range(0, len(data_source) - 1, eval_batch_size):
                data, targets = self.get_batch(data_source, i, eval_batch_size)
                output = self.model(data)
                total_loss = total_loss + len(data[0]) * self.criterion(output, targets).cpu().item()

        return total_loss / len(data_source)
    
    def train(self, train_data, test_data):
        def train_epoch(train_data, epoch):
            logs = []
            self.model.train() # Turn on the evaluation mode
            total_loss = 0.
            start_time = time.time()

            n = 0
            for batch, i in enumerate(range(0, len(train_data) - 1, self.batch_size)):
                n += 1
                data, targets = self.get_batch(train_data, i, self.batch_size)
                self.optimizer.zero_grad()
                output = self.model(data)
                loss = self.criterion(output, targets)
                loss.backward()
                nn.utils.clip_grad_norm_(self.model.parameters(), 0.7)
                self.optimizer.step()

                total_loss = total_loss + loss.item()
                log_interval = int(len(train_data) / self.batch_size / 5)
                if batch % log_interval == 0 and batch > 0:
                    cur_loss = total_loss / log_interval
                    logs.append(cur_loss)
                    elapsed = time.time() - start_time
                    print('| epoch {:4d} | {:5d}/{:5d} batches | '
                        'lr {:02.10f} | {:5.2f} ms | '
                        'loss {:5.7f}'.format(
                            epoch, batch, len(train_data) // self.batch_size, self.scheduler.get_lr()[0],
                            elapsed * 1000 / log_interval,
                            cur_loss))
                    # total_loss = 0
                    start_time = time.time()

            return logs, total_loss / n
        
        best_loss = torch.inf
        best_epoch = 0
        all_log = []
        for epoch in range(1, self.N_EPOCHS + 1):
            epoch_start_time = time.time()
            logs, cur_loss = train_epoch(train_data, epoch)
            val_loss = self.evaluate(test_data)
            
            all_log.append((cur_loss, val_loss))
            if val_loss < best_loss:
                best_loss = val_loss
                best_epoch = epoch
                print("----> Saving Best . . .")
                saverdir_check()
                torch.save(self.model.state_dict(), f'model_builder/transformers/version2/logs/models/transf_v2.0.pt')

            if (epoch % self.N_EPOCHS == 0):  # Valid model after last training epoch
                val_loss = self.evaluate(test_data)
                print('-' * 80)
                print('| end of epoch {:3d} | time: {:5.2f}s | valid loss: {:5.7f}'.format(epoch,
                                                                                        (time.time() - epoch_start_time),
                                                                                        val_loss))
                print('-' * 80)
            else:
                print('-' * 80)
                print('| end of epoch {:3d} | time: {:5.2f}s'.format(epoch, (time.time() - epoch_start_time)))
                print('-' * 80)

            self.scheduler.step()
        print("best epoch: ", best_epoch)
        return all_log, best_loss
    
    def predict(self, sequences):
        start_timer = time.time()
        self.model.eval()
        predicted_seq = torch.Tensor(0)
        real_seq = torch.Tensor(0)
        with torch.no_grad():
            for i in range(0, len(sequences) - 1):
                data, target = self.get_batch(sequences, i, 1)
                output = self.model(data)
                predicted_seq = torch.cat((predicted_seq, output[-1].view(-1).cpu()), 0)
                real_seq = torch.cat((real_seq, target[-1].view(-1).cpu()), 0)
        timed = time.time() - start_timer
        print(f"{timed} sec")

        return predicted_seq, real_seq


class DataBuilder:
    def __init__(self, 
                 stock_name, 
                 timepoint, 
                 duration: List,
                 input_window,
                 output_window,
                 split_rate,
                 device
                 ):
        """
            point: time point. ex: open price, close price
            split_rate: train, test split rate. set it as 1 if it is predict mode.
        """
        self.stock_name = stock_name
        if timepoint in ['Open', 'High', 'Low', 'Close', 'Volume']:
            self.timepoint = timepoint
        else:
            raise Exception("timepoint is incorrect. Must be one of 'Open', 'High', 'Low', 'Close', 'Volume'.")
        self.duration = duration
        self.input_window = input_window
        self.output_window = output_window
        self.split_rate = split_rate
        self.device = device        

    def df_downloader(self):
        # try:
            df = pd.read_csv(f"s3://stockproj2/perstockdb_allyears/{self.stock_name}.csv",
                            storage_options={
                                "key": decrypt(AWS_ACCESS_KEY),
                                "secret": decrypt(SECRET_ACCESS_KEY)
                            })
            return df
        # except:
        #     return "Stock doesnt exist or filepath might be changed."

    def preprocessor(self):
        df = self.df_downloader()
        if isinstance(df, pd.DataFrame):
            if self.duration[1] == -1:
                prices = df[self.timepoint][self.duration[0]:]
            else:
                prices = df[self.timepoint][self.duration[0]:self.duration[1]]
                
            prices = prices[prices != 0]
            log_prices = np.diff(np.log(prices))
            # log_prices = np.log(prices)
            
            return log_prices
        
        raise Exception(self.df)
        
    def sequencedata_getter(self):
        def create_inout_sequences(input_data, input_window, output_window):
            inout_seq = []
            L = len(input_data)
            for i in range(L - input_window - output_window):
                train_seq = input_data[i:i + input_window]
                train_label = input_data[i + output_window: i + input_window + output_window]
                inout_seq.append((train_seq, train_label))

            return torch.FloatTensor(inout_seq)
        
        log_prices = self.preprocessor()
        split = round(self.split_rate * len(log_prices))
        train_data = log_prices[:split]
        test_data = log_prices[split:]

        train_data = train_data.cumsum()
        # train_data = 2 * train_data  # Training data scaling

        test_data = test_data.cumsum()

        train_sequence = create_inout_sequences(train_data, self.input_window, self.output_window)
        train_sequence = train_sequence[:-self.output_window]

        test_sequence = create_inout_sequences(test_data, self.input_window, self.output_window)
        test_sequence = test_sequence[:-self.output_window]
        
        return train_sequence.to(self.device), test_sequence.to(self.device)
    