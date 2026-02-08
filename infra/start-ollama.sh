#!/bin/sh
# Start ollama serve and pull the model
exec ollama serve & sleep 3 && ollama pull tinyllama && wait