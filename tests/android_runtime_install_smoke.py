#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Exercise the real Java runtime installer, including its interrupted-update path."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("source", type=Path)
parser.add_argument("--archive", type=Path, help="Optionally count reads for a real runtime ZIP")
args = parser.parse_args()
installer = args.source / "build_files/android/apk/app/src/main/java/org/blender/blender/BlenderRuntime.java"
java_home = os.environ.get("JAVA_HOME")
javac = str(Path(java_home) / "bin/javac") if java_home else "javac"
java = str(Path(java_home) / "bin/java") if java_home else "java"

harness = r"""
package org.blender.blender;

import java.io.*;
import java.nio.file.*;
import java.util.Random;
import java.util.zip.*;

public class RuntimeInstallTest {
  private static final String MARKER = ".installed-5.3";
  private static final String SCRIPT = "scripts/startup/bl_ui/__init__.py";

  private static class ReadCounter extends FilterInputStream {
    int calls;
    ReadCounter(InputStream input) { super(input); }
    @Override public int read() throws IOException {
      calls++;
      return super.read();
    }
    @Override public int read(byte[] bytes, int offset, int length) throws IOException {
      calls++;
      return super.read(bytes, offset, length);
    }
  }

  private static void entry(ZipOutputStream zip, String name, byte[] bytes) throws IOException {
    zip.putNextEntry(new ZipEntry(name));
    zip.write(bytes);
    zip.closeEntry();
  }

  private static byte[] archive(byte[] content, boolean invalid) throws IOException {
    ByteArrayOutputStream bytes = new ByteArrayOutputStream();
    try (ZipOutputStream zip = new ZipOutputStream(bytes)) {
      entry(zip, SCRIPT, content);
      entry(zip, "datafiles/a", new byte[] {1});
      entry(zip, "python/lib/a", new byte[] {2});
      if (invalid) {
        entry(zip, "../escaped-file", new byte[] {3});
      }
    }
    return bytes.toByteArray();
  }

  private static void countReads(Path root, InputStream rawOld, InputStream rawNew) throws IOException {
    ReadCounter oldInput = new ReadCounter(rawOld);
    byte[] buffer = new byte[64 * 1024];
    try (ZipInputStream zip = new ZipInputStream(oldInput)) {
      while (zip.getNextEntry() != null) {
        while (zip.read(buffer) != -1) {}
      }
    }

    ReadCounter newInput = new ReadCounter(rawNew);
    assert BlenderRuntime.install(root, MARKER, "10", () -> newInput);
    assert newInput.calls * 20 < oldInput.calls : newInput.calls + " vs " + oldInput.calls;
    System.out.println("Compressed source reads: " + oldInput.calls + " before, "
        + newInput.calls + " with buffering");
  }

  public static void main(String[] args) throws IOException {
    Path parent = Path.of(args[0]);
    Path root = parent.resolve("runtime");
    byte[] content = new byte[2 * 1024 * 1024];
    new Random(31).nextBytes(content);
    byte[] original = archive(content, false);
    countReads(root, new ByteArrayInputStream(original), new ByteArrayInputStream(original));
    assert Files.mismatch(root.resolve(SCRIPT), Files.write(parent.resolve("expected"), content)) == -1;
    assert !BlenderRuntime.install(root, MARKER, "10", () -> {
      throw new AssertionError("warm launch reopened the archive");
    });

    byte[] invalid = archive(new byte[] {3}, true);
    try {
      BlenderRuntime.install(root, MARKER, "11", () -> new ByteArrayInputStream(invalid));
      throw new AssertionError("accepted invalid archive");
    }
    catch (IOException expected) {
      assert Files.readString(root.resolve(MARKER)).equals("10");
      assert !Files.exists(parent.resolve("escaped-file"));
    }
    byte[] update = archive(new byte[] {4}, false);
    assert BlenderRuntime.install(root, MARKER, "11", () -> new ByteArrayInputStream(update));
    assert Files.size(root.resolve(SCRIPT)) == 1;
    Path stage = root.resolveSibling("runtime.installing");
    Files.move(root, stage);
    assert BlenderRuntime.install(root, MARKER, "11", () -> {
      throw new AssertionError("failed to reuse completed staging directory");
    });
    assert Files.readString(root.resolve(MARKER)).equals("11");
    assert !Files.exists(stage);
    if (args.length > 1) {
      Path runtimeZip = Path.of(args[1]);
      countReads(parent.resolve("app-runtime"), Files.newInputStream(runtimeZip),
                 Files.newInputStream(runtimeZip));
    }
    System.out.println("PASS: cold and warm runtime installation, bad archive, and interrupted update");
  }
}
"""

with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    test = root / "RuntimeInstallTest.java"
    test.write_text(harness)
    subprocess.run([javac, "-d", tmp, installer, test], check=True)
    command = [java, "-ea", "-classpath", tmp, "org.blender.blender.RuntimeInstallTest", tmp]
    if args.archive is not None:
        command.append(str(args.archive))
    subprocess.run(command, check=True)
