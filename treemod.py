# -*- coding:utf-8 -*-
"""
Copyright (C) {2016} {Accelight Inc.}
"""

import sys, os, datetime

class Node:
	def __init__(self, leftTime="", rightTime="", isdir=None, next=None, child=None, name=None, status=None, path=None, parent=None):
		self.next = next
		self.child = child
		self.status = status #diffした時の結果．l,r,d,iのいずれか / should be one from l,r,d,i
		self.name = name
		self.path = path
		self.parent = parent
		self.leftTime = leftTime
		self.rightTime = rightTime
		self.isdir = isdir
		self.tail = None
	def show_info(self):
		print("----------------------------------")
		print(self)
		print("name: " + str(self.name))
		print("isdir: " + str(self.isdir))
		print("status: " + str(self.status))
		print("parent: " + str(self.parent))
		print("child: " + str(self.child))
		print("next: " + str(self.next))
		print("leftTime: " + str(self.leftTime))
		print("rightTime: " + str(self.rightTime))

class Tree(Node):
	def __init__(self, name, left, right, node_dict=None):
		root = Node(name = name, status="")
		self.root = root
		self.node_dict = node_dict if node_dict is not None else {}
		self.left = left
		self.right = right
	def set_Node(self, parent, node):
		if parent.child is None:
			parent.child = node
			parent.tail = node
		else:
			parent.tail.next = node
			parent.tail = node


def make_Tree(tree, path, status):
	var = 0
	key = ["/".join(path[0:i+1]) for i in range(len(path))] #挿入するノードのキー=そのノードのrootからのフルパス / key of node inserted = full path from root of the node
	while var < len(path):
		left_path = tree.left + "/" + key[var] #full path 
		right_path = tree.right + "/" + key[var] #full path
		if var == len(path) - 1:
			left_time_stamp = getTimeStamp(left_path)
			right_time_stamp = getTimeStamp(right_path)
		else:
			left_time_stamp = ""
			right_time_stamp = ""
		isdir = checkIsDir(left_path) or checkIsDir(right_path)
		if var == 0:
			if key[var] not in tree.node_dict:
				if len(path) == 1:
						tree.node_dict[key[var]] = Node(name=path[var], isdir=isdir, status=status, parent=tree.root, leftTime=left_time_stamp, rightTime=right_time_stamp)
				else:
						tree.node_dict[key[var]] = Node(name=path[var], isdir=isdir, status="", parent=tree.root, leftTime=left_time_stamp, rightTime=right_time_stamp)
				tree.set_Node(parent=tree.root, node=tree.node_dict[key[var]])
			else:
				if len(path) == 1:
					tree.node_dict[key[var]].status = status
		elif 0 < var < len(path)-1:
			if key[var] not in tree.node_dict:
				tree.node_dict[key[var]] = Node(name=path[var], isdir=isdir, status="", parent=tree.node_dict[key[var-1]], leftTime=left_time_stamp, rightTime=right_time_stamp)
				tree.set_Node(parent=tree.node_dict[key[var-1]], node=tree.node_dict[key[var]])
			else:
				pass
		elif var == len(path) -1:
			if key[var] in tree.node_dict:
				tree.node_dict[key[var]].status = status
			else:
				tree.node_dict[key[var]] = Node(name=path[var], isdir=isdir, status=status, parent=tree.node_dict[key[var-1]], leftTime=left_time_stamp, rightTime=right_time_stamp)
				tree.set_Node(parent=tree.node_dict[key[var-1]], node=tree.node_dict[key[var]])
		var += 1
	return key

def getTimeStamp(path):
	try:
		time=os.stat(path).st_mtime
		time=datetime.datetime.fromtimestamp(time)
		time=time.strftime("%Y-%m-%d %H:%M:%S")
	except OSError:
		time=""
	return time

def checkIsDir(path):
	try:
		return os.path.isdir(path)
	except OSError:
		return False



if __name__ == "__main__":
	sys.exit()
