# -*- coding:utf-8 -*-
"""
Copyright (C) {2016} {Accelight Inc.}
"""
#specification about coding above must be stated in 1st or 2nd line

import sys, os, re, subprocess, curses, locale, unicodedata, shutil, treemod, filecmp, argparse

def CheckArgument():
	parser = argparse.ArgumentParser()
	parser.add_argument('dirs', nargs=2, help="input two dirs you want to compare")
	parser.add_argument("-l", "--list", help="display files in list style", action="store_true") 
	parser.add_argument("-s", "--show", help="show identical files", action="store_true")
	parser.add_argument("-w", "--space", help="ignore space", action="store_true")
	parser.add_argument("-i", "--case", help="ignore case", action="store_true")
	parser.add_argument("-B", "--blank", help="ignore blank line", action="store_true")
	parser.add_argument("-b", "--o-space", help="ignore when only space changed", action="store_true")
	parser.add_argument("-e", "--tab", help="ignore tab expansion", action="store_true")
	parser.add_argument("-v", "--version", action='version', version='linmerge v1.1')
	parser.add_argument("-x", "--exclude", help="exclued following dirs", action='append')
	args=parser.parse_args()
	return args


def GetDiffResults(args):
	dirs = args.dirs
	#replace dirs for fullpath beginning with /
	for i in 0, 1:
		dirs[i] = dirs[i].rstrip("/")
		if not dirs[i].startswith("/"):
			dirs[i] = os.getcwd() + "/" + dirs[i]
	#check dir exist or not
	if not (os.path.isdir(dirs[0]) and os.path.isdir(dirs[1])):
		print("ERROR:No such directory")
		sys.exit()
	#オプションをチェック
	#check option
	flags = ["-rq"]
	if args.show:
		flags.append("-s")
	if args.space:
		flags.append("-w")
	if args.case:
		flags.append("-i")
	if args.blank:
		flags.append("-B")
	if args.o_space:
		flags.append("-b")
	if args.tab:
		flags.append("-e")
	
	#chedk if there is exclude option
	if args.exclude is not None:
		for word in args.exclude:
			flags.append("--exclude=" + word)

	env = os.environ.copy()
	env["LANG"] = "C"
	cmd = ["diff"] + flags + [dirs[0], dirs[1]]
	p = subprocess.Popen(cmd, shell=False, env=env, stderr=subprocess.PIPE, stdout=subprocess.PIPE)
	stdout_ori, stderr = p.communicate()
	if p.returncode == 2:
		print("ERROR: diff command failed:\n" + stderr.decode("utf-8", "ignore"))
		sys.exit(1)
	stdout = stdout_ori.decode("utf-8", "ignore") 
	diff_results = stdout.splitlines()
	#diffの結果が空リストでないかチェック
	#check if diff_results is empty or not
	if diff_results == []:
		print("There is no differnce. App quits.")
		sys.exit()
	return dirs[0], dirs[1], diff_results

def ParseDiffResult(diff_result):
	if diff_result.startswith("Only in "):
		location, name = diff_result[len("Only in "):].rsplit(": ", 1)
		return "only", location, name, None
	if diff_result.startswith("Files "):
		if diff_result.endswith(" are identical"):
			body = diff_result[len("Files "):-len(" are identical")]
			status = "i"
		elif diff_result.endswith(" differ"):
			body = diff_result[len("Files "):-len(" differ")]
			status = "d"
		else:
			return None, None, None, None
		left_file, right_file = body.rsplit(" and ", 1)
		return "both", left_file, right_file, status
	return None, None, None, None

def IsPathUnder(path, root):
	try:
		return os.path.commonpath([path, root]) == root
	except ValueError:
		return False

def DiffEditorCommand(*paths):
	if shutil.which("nvim") is not None:
		return ["nvim", "-d"] + list(paths)
	return ["vimdiff"] + list(paths)


def MakeTreeFromDiffResults(left_path, right_path, diff_results):
	tree = treemod.Tree(name="root", left=left_path, right=right_path)
	left_depth = len(left_path.split("/"))
	right_depth = len(right_path.split("/"))
	for diff_result in diff_results:
		result_type, first_path, second_path, status = ParseDiffResult(diff_result)
		if result_type == "only":
			tmp_path_str = first_path
			path_list = tmp_path_str.split("/")
			path_list.append(second_path)
			if IsPathUnder(first_path, left_path):#左のみに存在 / only exists in left
				del path_list[0:left_depth]
				treemod.make_Tree(tree, path=path_list, status="l")
			else:#右のみに存在 only exists in right
				del path_list[0:right_depth]
				treemod.make_Tree(tree, path=path_list, status="r")
		elif result_type == "both":#左右に存在 / exist in both
			path_list = first_path.split("/")
			del path_list[0:left_depth]
			treemod.make_Tree(tree, path=path_list, status=status)
	return tree

#MakeTreeFromDiffResultsからの変化を最小にしたので冗長．改良の余地あり．
#made changes from MakeTreeFromDiffResults are smallest, can be improved
def MakeRecursiveTreeFromDiffResults(left_path, right_path, diff_results):
	tree = treemod.Tree(name="root", left=left_path, right=right_path)
	left_depth = len(left_path.split("/"))
	right_depth = len(right_path.split("/"))
	for diff_result in diff_results:
		result_type, first_path, second_path, status = ParseDiffResult(diff_result)
		if result_type == "only":
			tmp_path_str = first_path
			path_list = tmp_path_str.split("/")
			path_list.append(second_path)
			if IsPathUnder(first_path, left_path):#左のみ / only exists in left
				del path_list[0:left_depth]
				path_list=["/".join(path_list)]
				treemod.make_Tree(tree, path=path_list, status="l")
			else:#右のみ / only exists in right 
				del path_list[0:right_depth]
				path_list=["/".join(path_list)]
				treemod.make_Tree(tree, path=path_list, status="r")
		elif result_type == "both":
			path_list = first_path.split("/")
			del path_list[0:left_depth]
			path_list=["/".join(path_list)]
			treemod.make_Tree(tree, path=path_list, status=status)
	return tree

def CheckRecursiveFlagAndMakeTree(is_recursive, left_path, right_path, diff_results):
	if is_recursive == True:
		return MakeRecursiveTreeFromDiffResults(left_path, right_path, diff_results)
	else:
		return MakeTreeFromDiffResults(left_path, right_path, diff_results)



"""
draw window
"""
class CursesApp(object):
	def __init__(self, stdscr):
		self.stdscr = stdscr
		try:
			curses.curs_set(0) #カーソルを表示しない / hide cursor
		except curses.error:
			pass
		self.stdscr.keypad(1) #エスケープシーケンスが解釈される / interprete escape sequences generated by keys
		self.x=0
		self.y=0
		(self.h, self.w)=self.stdscr.getmaxyx() #高さ，幅を取得 / get height and width of sceen

class suspend_curses():
	def __enter__(self):
		curses.endwin()
	def __exit__(self, exc_type, exc_val, tb):
		newscr = curses.initscr()
		newscr.refresh()
		curses.doupdate()


"""
pad for drawing
"""
class PadList(object):
	__slots__=['top', 'left', 'bottom', 'right', 'lines', 'topline', 'selected', 'items', 'pad', 'format']
	def __init__(self, top, left, bottom, right, lines):
		self.top=top
		self.left=left
		self.right=right
		self.bottom=bottom
		self.lines=lines
		self.topline=0
		self.selected=0
		self.items={}
		self.format="%-"+("%d" % (self.right-self.left-1))+"s" #文字列を左寄せ / left-align
		self.pad=curses.newpad(self.lines, self.right-self.left)

	def charWidth(self, char):
		if unicodedata.combining(char):
			return 0
		if unicodedata.east_asian_width(char) in ("F", "W"):
			return 2
		return 1

	def truncateText(self, text, max_width):
		width = 0
		chars = []
		for char in text:
			char_width = self.charWidth(char)
			if width + char_width > max_width:
				break
			chars.append(char)
			width += char_width
		return "".join(chars)

	def textWidth(self, text):
		return sum(self.charWidth(char) for char in text)

	def fitText(self, text, width):
		text = self.truncateText(text, width)
		return text + " " * (width - self.textWidth(text))

	def setText(self, y, x, text, attrib = curses.A_NORMAL):
		if y < 0 or y >= self.lines:
			return
		self.items[y]=text
		max_width = self.right - self.left - x - 1
		if max_width <= 0:
			return
		self.pad.addstr(y, x, self.truncateText(text, max_width), attrib)
        
	def select(self, index):
		height=self.bottom-self.top
		if index<0: 
			index=0
		if index>=self.lines: 
			index=self.lines-1
		if index<self.topline:
			self.topline=index
		if index>self.topline+height:
			self.topline=index-height
		if self.topline+height>self.lines:
			self.topline=self.lines-height
		if self.selected!=index:
			self.setText(self.selected, 0, self.items[self.selected], color())
			self.selected=index
		self.setText(self.selected, 0, self.items[self.selected], color("mw","R"))
		self.refresh()

	def next(self):
		self.select(self.selected+1)
	def prev(self):
		self.select(self.selected-1)
	def refresh(self):
		self.pad.refresh(self.topline, 0, self.top, self.left, self.bottom, self.right)
	def clear(self):
		self.pad.erase()
		self.refresh()


"""
file system
"""
class Filer(CursesApp):
	__slots__=['callbacks']
	def __init__(self, stdscr, tree):
		CursesApp.__init__(self, stdscr)
		self.selected = 0
		self.topline = 0
		self.format = "%-"+("%d" % (self.w-1))+"s"
		self.mainPad = None
		self.dirInfoPad = None
		self.cmdPad = None
		self.titlePad = None
		self.tree = tree
		self.start = tree.root
		self.oldNode=treemod.Node(name="..", status="")
		self.path = ""
		self.setPadInfo()
		self.mainPad.select(0)
		self.AllPadRefresh()
		# keyboard callbacks
		self.callbacks={}
		self.callbacks[ord('q')]=self.retTrue
		self.callbacks[0x1b]=self.retTrue
		self.callbacks[ord('j')]=self.Down
		self.callbacks[curses.KEY_DOWN]=self.Down
		self.callbacks[ord('k')]=self.Up
		self.callbacks[curses.KEY_UP]=self.Up
		self.callbacks[ord('g')]=self.First
		self.callbacks[ord('G')]=self.Last
		self.callbacks[0x0a]=self.Enter
		self.callbacks[ord("h")]=self.CpToLeft
		self.callbacks[ord("l")]=self.CpToRight
		self.callbacks[curses.KEY_RESIZE]=self.Resize

	def setPadInfo(self):
		self.current_nodes=[]
		child =self.start.child
		if self.path != "":
			self.current_nodes.append(self.oldNode)
		while child is not None:
			self.current_nodes.append(child)
			child = child.next

		#title pad
		self.titlePad = PadList(0, 0, 1, self.w-1, 1)
		self.titlePad.setText(0, 0, "linmerge", color("bc","B"))
		self.titlePad.refresh()

		#ディレクトリ情報のpad / directory pad
		self.dirInfoPad = PadList(8, 0, 8, self.w-1, 1)
		self.dirInfoPad.setText(0, 0, "Left: " + self.tree.left + self.path, color("gb"))	
		self.dirInfoPad.setText(0, int(self.w/2), "Right: " + self.tree.right + self.path, color("gb"))
		self.dirInfoPad.refresh()

		#コマンドラインのpad / command pad
		self.cmdPad=PadList(9, 0, 9, self.w-1, 1)
		self.cmdPad.setText(0, 0, "> ", color("yb")) 
		self.cmdPad.refresh()

		#使い方のテキストを表示するためのpad / text pad to show how to use
		self.textPad=PadList(1, 0, 6, self.w-1, 6)
		#qで終了．Enterでディレクトリin/ファイルを開く．h-lで左-右マージ
		#q:exit Enter:directory in / open file, h-l:merge to left/right
		self.textPad.setText(0, 0, "="*(self.w-5), color("cb","B")) 
		self.textPad.setText(1, 0, "k:scroll up, g:scroll top", color("cb","B")) 
		self.textPad.setText(2, 0, "h:merge to left,  l:merge to right", color("cb","B")) 
		self.textPad.setText(3, 0, "j:scroll to down, G:scroll to bottom", color("cb","B")) 
		self.textPad.setText(4, 0, "q / ESC :exit", color("cb","B")) 
		self.textPad.setText(5, 0, "="*(self.w-5), color("cb","B")) 
		self.textPad.refresh()
		#メインのPad / main pad
		time_len = 20
		status_len = 6
		time_space = "                   "
		joint_space = "    "
		if self.mainPad:
			self.selected = self.mainPad.selected
			self.mainPad.clear()
		self.mainPad=PadList(top=10, left=0, bottom=self.h-2, right=self.w-1, lines=len(self.current_nodes))
		name_width = self.w - 2*time_len - status_len - self.mainPad.textWidth(joint_space)*3 - 3
		name_width = max(1, name_width)
		for i, node in enumerate(self.current_nodes):
			if node.isdir == True:
				name_text = node.name +"/"
			else:
				name_text = node.name
			folder_text = self.mainPad.fitText(name_text, name_width)
			if node.status == "l":
				info_text = joint_space.join(["L     ", node.leftTime, time_space])
			elif node.status == "r":
				info_text = joint_space.join(["     R", time_space, node.rightTime])
			elif node.status == "d":
				info_text = joint_space.join(["L != R", node.leftTime, node.rightTime])
			elif node.status == "i":
				info_text = joint_space.join(["L == R", node.leftTime, node.rightTime])
			else: #選択したノードがフォルダかつ左右に存在 / node selected is folder and exists in both
				info_text = joint_space.join([" DIR  ", node.leftTime, node.rightTime])
			text = joint_space.join([folder_text, info_text])
			if re.search(r"\A\.{2}", text.strip()) is not None:   #上のディレクトリに戻るための選択肢を表示 / back to upper dir
				text = "<< back"
			self.mainPad.setText(i, 0, text)
	def Enter(self):
		node = self.current_nodes[self.mainPad.selected]
		if node.name == "..":
			parts = self.path.split("/")
			parts.pop(-1)
			self.path = "/".join(parts)
			self.start = self.start.parent
			self.setPadInfo()
			self.mainPad.select(0)
			self.AllPadRefresh()
		elif node.status == "l": 
			tmp_path = self.tree.left + self.path + "/" + node.name
			if node.isdir:
				pass
			else:
				cmd = DiffEditorCommand(tmp_path)
				cmd_result = self.ExecuteShellCmd(cmd)
				if cmd_result==True:
					while node != None:
						node.leftTime=treemod.getTimeStamp(tmp_path)
						node = node.parent
					self.setPadInfo()
					self.mainPad.select(self.selected)
					self.AllPadRefresh()
		elif node.status == "r": 
			tmp_path = self.tree.right + self.path + "/" + node.name
			if node.isdir:
				pass
			else:
				cmd = DiffEditorCommand(tmp_path)
				cmd_result = self.ExecuteShellCmd(cmd)
				if cmd_result==True:
					while node != None:
						node.rightTime=treemod.getTimeStamp(tmp_path)
						node = node.parent
					self.setPadInfo()
					self.mainPad.select(self.selected)
					self.AllPadRefresh()
		elif node.status == "d" or node.status == "i":
			left_path = self.tree.left + self.path + "/" + node.name
			right_path = self.tree.right + self.path + "/" + node.name
			cmd = DiffEditorCommand(left_path, right_path)
			cmd_result = self.ExecuteShellCmd(cmd, skip_ask=True)
			if cmd_result==True:
				if filecmp.cmp(left_path, right_path, shallow=False):
					node.status="i"
				else:
					node.status="d"
				while node != None:
					node.leftTime=treemod.getTimeStamp(left_path)
					node.rightTime=treemod.getTimeStamp(right_path)
					node = node.parent
				self.setPadInfo()
				self.mainPad.select(self.selected)
				self.AllPadRefresh()
		else: #選択したノードがフォルダかつ左右に存在 / node selected is folder and exists in both
			self.start = node
			self.path = self.path + "/" + node.name
			self.setPadInfo()
			self.mainPad.select(1 if len(self.current_nodes) > 1 else 0)	#一番上にくる<< backを飛ばして次のインデッックスから / select first index (pass "<<back" button)
			self.AllPadRefresh()
	def AllPadRefresh(self):
		self.cmdPad.setText(0, 0, "> ", color("yb")) 
		self.cmdPad.refresh()
		self.mainPad.refresh()
	def Resize(self):
		(self.h, self.w) = self.stdscr.getmaxyx()
		self.setPadInfo()
		self.mainPad.select(self.selected)
		self.AllPadRefresh()
	def CpToLeft(self):
		node = self.current_nodes[self.mainPad.selected] 
		left_path = self.tree.left + self.path + "/" + node.name
		right_path = self.tree.right + self.path + "/" + node.name
		cmd = ["cp", "-rf", right_path, left_path]
		if node.status=="r" or node.status=="d":
			cmd_result=self.ExecuteShellCmd(cmd)
			if cmd_result == True:
				time_stamp=treemod.getTimeStamp(left_path)
				node.status="i"
				while node != None:
					node.leftTime=time_stamp
					node = node.parent
				self.setPadInfo()
				self.mainPad.select(self.selected)
				self.AllPadRefresh()
		else:
			pass
		self.mainPad.refresh()
	def CpToRight(self):
		node = self.current_nodes[self.mainPad.selected] 
		left_path = self.tree.left + self.path + "/" + node.name
		right_path = self.tree.right + self.path + "/" + node.name
		cmd = ["cp", "-rf", left_path, right_path]
		if node.status=="l" or node.status=="d":
			cmd_result=self.ExecuteShellCmd(cmd)
			if cmd_result == True:
				time_stamp=treemod.getTimeStamp(right_path)
				node.status="i"
				while node != None:
					node.rightTime=time_stamp
					node = node.parent
				self.setPadInfo()
				self.mainPad.select(self.selected)
				self.AllPadRefresh()
		else:
			pass
		self.mainPad.refresh()
	def ExecuteShellCmd(self, cmd, skip_ask=False):
		cmd_text = " ".join(cmd)
		if not skip_ask: #when skip_ask=True, exec cmd without ask via cmdPad
			self.cmdPad.setText(0, 0, "> " + cmd_text + "    [y/n]?", color("yb"))
			self.cmdPad.refresh()
			c = self.mainPad.pad.getch()	
		else:
			c = ord("y")

		if c == ord("y"):
			with suspend_curses():
				subprocess.call(cmd, shell=False)
			return True
		elif c == ord("n") or c == ord("j") or c == ord("k") or c == ord("g") or c == ord("G"):
			self.cmdPad.clear()
			self.cmdPad.setText(0, 0, ">", color("yb"))
			self.cmdPad.refresh()
			return False
		else:
			return None

	def Down(self):
		self.mainPad.next()
	def Up(self):
		self.mainPad.prev()
	def First(self):
		self.mainPad.select(0)
	def Last(self):
		self.mainPad.select(len(self.current_nodes)-1)
	def retTrue(self):
		return True
	def default(self, c):
		pass
	def loop(self):
		while 1:
			c = self.mainPad.pad.getch() # stdscrのgetchだと画面が更新されない / do not use stdscr.getch, screen won't refresh
			if c in self.callbacks:
				if self.callbacks[c]():
					break
			else:
				self.default(c)

"""
色の設定 / set color
"""
colorlist = {}

def setColor():
	global colorlist
	curses.start_color()
	if curses.has_colors():	#when terminal has color
		curses.use_default_colors()
		#curses.init_pair(1, "fore", "back")
		#red green yellow blue magenta cyan white
		curses.init_pair(1, curses.COLOR_BLACK, curses.COLOR_CYAN)
		curses.init_pair(2, curses.COLOR_GREEN, curses.COLOR_BLACK)
		curses.init_pair(3, curses.COLOR_MAGENTA, curses.COLOR_WHITE)
		curses.init_pair(4, curses.COLOR_CYAN, curses.COLOR_BLACK)
		curses.init_pair(5, curses.COLOR_RED, curses.COLOR_BLACK)
		curses.init_pair(6, curses.COLOR_YELLOW, curses.COLOR_BLACK)
		colorlist["bc"]=curses.color_pair(1)
		colorlist["gb"] = curses.color_pair(2)
		colorlist["mw"] = curses.color_pair(3)
		colorlist["cb"] = curses.color_pair(4)
		colorlist["rb"] = curses.color_pair(5)
		colorlist["yb"] = curses.color_pair(6)
	colorlist[""] = curses.A_NORMAL
	colorlist["R"] = curses.A_REVERSE
	colorlist["B"] = curses.A_BOLD
	colorlist["BL"] = curses.A_BLINK
	colorlist["D"] = curses.A_DIM
	colorlist["S"] = curses.A_STANDOUT
	colorlist["U"] = curses.A_UNDERLINE

def color( color1=None, color2=None): 
	global colorlist
	if color1 in colorlist:	#ターミナルがカラーに対応している時の色 / when terminal has color
		return colorlist[color1]
	elif color2 in colorlist: #ターミナルがカラーに対応していない時の色 / when terminal does not have color
		return  colorlist[color2]
	else:   #利用可能な色を指定しなかった時は白黒のノーマル / if both color are not available use normal color
		return colorlist[""]

def main(stdscr, tree):
	locale.setlocale(locale.LC_ALL, "")
	setColor()
	app=Filer(stdscr=stdscr, tree=tree)
	app.loop()


if __name__=='__main__':
	args = CheckArgument()
	left_path, right_path, diff_results = GetDiffResults(args)
	tree = CheckRecursiveFlagAndMakeTree(args.list, left_path, right_path, diff_results)
	curses.wrapper(main, tree)
