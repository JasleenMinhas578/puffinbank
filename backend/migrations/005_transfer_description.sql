-- What a transfer is for, as the sender wrote it. Shown in both customers' history.
ALTER TABLE transactions ADD COLUMN description TEXT NOT NULL DEFAULT '' CHECK (char_length(description) <= 80);
