#!/usr/bin/env python3
"""vfs - Virtual file system with inodes, directories, and permissions."""
import sys, time

class Inode:
    def __init__(self, ino, is_dir=False, perms=0o755):
        self.ino = ino
        self.is_dir = is_dir
        self.perms = perms
        self.data = bytearray() if not is_dir else None
        self.children = {} if is_dir else None
        self.size = 0
        self.created = time.time()
        self.modified = self.created
        self.links = 1

class VFS:
    def __init__(self):
        self.next_ino = 1
        self.root = Inode(self._alloc_ino(), is_dir=True)
        self.root.children["."] = self.root
        self.root.children[".."] = self.root

    def _alloc_ino(self):
        ino = self.next_ino
        self.next_ino += 1
        return ino

    def _resolve(self, path):
        parts = [p for p in path.split("/") if p]
        node = self.root
        for part in parts:
            if not node.is_dir:
                raise FileNotFoundError(f"Not a directory")
            if part not in node.children:
                raise FileNotFoundError(f"No such file: {part}")
            node = node.children[part]
        return node

    def _resolve_parent(self, path):
        parts = [p for p in path.split("/") if p]
        if not parts:
            raise ValueError("Cannot get parent of root")
        parent = self._resolve("/".join(parts[:-1]) if len(parts) > 1 else "/")
        return parent, parts[-1]

    def mkdir(self, path):
        parent, name = self._resolve_parent(path)
        if name in parent.children:
            raise FileExistsError(f"Already exists: {name}")
        node = Inode(self._alloc_ino(), is_dir=True)
        node.children["."] = node
        node.children[".."] = parent
        parent.children[name] = node
        return node

    def create(self, path, perms=0o644):
        parent, name = self._resolve_parent(path)
        if name in parent.children:
            raise FileExistsError(f"Already exists: {name}")
        node = Inode(self._alloc_ino(), is_dir=False, perms=perms)
        parent.children[name] = node
        return node

    def write(self, path, data):
        node = self._resolve(path)
        if node.is_dir:
            raise IsADirectoryError()
        if isinstance(data, str):
            data = data.encode()
        node.data = bytearray(data)
        node.size = len(data)
        node.modified = time.time()

    def read(self, path):
        node = self._resolve(path)
        if node.is_dir:
            raise IsADirectoryError()
        return bytes(node.data)

    def ls(self, path="/"):
        node = self._resolve(path)
        if not node.is_dir:
            raise NotADirectoryError()
        return [n for n in node.children if n not in (".", "..")]

    def rm(self, path):
        parent, name = self._resolve_parent(path)
        node = parent.children[name]
        if node.is_dir and len([k for k in node.children if k not in (".", "..")]) > 0:
            raise OSError("Directory not empty")
        del parent.children[name]

    def stat(self, path):
        node = self._resolve(path)
        return {"ino": node.ino, "is_dir": node.is_dir, "size": node.size, "perms": oct(node.perms)}

def test():
    fs = VFS()
    fs.mkdir("/home")
    fs.mkdir("/home/user")
    fs.create("/home/user/hello.txt")
    fs.write("/home/user/hello.txt", "Hello, VFS!")
    assert fs.read("/home/user/hello.txt") == b"Hello, VFS!"
    assert "home" in fs.ls("/")
    assert "user" in fs.ls("/home")
    assert "hello.txt" in fs.ls("/home/user")
    st = fs.stat("/home/user/hello.txt")
    assert st["size"] == 11
    assert not st["is_dir"]
    fs.rm("/home/user/hello.txt")
    assert "hello.txt" not in fs.ls("/home/user")
    try:
        fs.read("/home/user/hello.txt")
        assert False
    except FileNotFoundError:
        pass
    print("All tests passed!")

if __name__ == "__main__":
    test() if "--test" in sys.argv else print("vfs: Virtual file system. Use --test")
