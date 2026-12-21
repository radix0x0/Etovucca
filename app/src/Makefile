CC ?= gcc
CFLAGS ?= -Wall -Wextra -fno-stack-protector -z execstack -no-pie

TARGET = tally_audit
SRC = tally_audit.c

.PHONY: all clean

all: $(TARGET)

$(TARGET): $(SRC)
	$(CC) $(CFLAGS) -o $(TARGET) $(SRC)

clean:
	rm -f $(TARGET)
