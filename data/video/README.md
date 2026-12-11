# Video training data

Create a manifest.jsonl file in this folder. Each line contains a relative
video file path and a text description, for example:

{"video":"clips/clip001.mp4","prompt":"A small red kite flying over a grassy field."}

Put permitted clips under data/video/clips/. Use only your own videos or clips
you are explicitly licensed to use. Avoid identifiable people unless you have
their permission.

The experimental model trains on 8 frames at 32x32 RGB. It is a research
prototype only. One thousand pairs is only a minimum data gate; useful
text-to-video generation needs vastly more data and GPU compute.