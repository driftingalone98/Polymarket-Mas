import { Request, Response } from 'express';
import prisma from '../db/client';
import { comparePassword } from '../utils/password';
import { generateToken } from '../utils/jwt';
import { LoginRequest, LoginResponse } from '../types';

export const login = async (
  req: Request<{}, LoginResponse, LoginRequest>,
  res: Response<LoginResponse | { error: string }>
) => {
  try {
    const { username, password } = req.body;

    if (!username || !password) {
      return res.status(400).json({ error: '用户名和密码不能为空' });
    }

    const user = await prisma.user.findUnique({
      where: { username },
    });

    if (!user) {
      return res.status(401).json({ error: '用户名或密码错误' });
    }

    const isValidPassword = await comparePassword(password, user.password);
    if (!isValidPassword) {
      return res.status(401).json({ error: '用户名或密码错误' });
    }

    const token = generateToken({
      userId: user.id,
      username: user.username,
    });

    res.json({
      token,
      username: user.username,
    });
  } catch (error) {
    console.error('登录错误:', error);
    res.status(500).json({ error: '服务器内部错误' });
  }
};

